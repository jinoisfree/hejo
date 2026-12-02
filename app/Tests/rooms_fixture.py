"""AT70/71/80: actual AppKit client + actual gate + fake Hermes, isolated home only."""
import asyncio
from itertools import groupby
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from aiohttp import ClientSession

async def main():
    root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root))
    with tempfile.TemporaryDirectory(prefix='hejo-rooms-') as directory:
        os.environ['HERMES_HOME']=str(Path(directory)/'server');os.environ['HEJO_ALLOWED_USERS']='owner'
        from hermes_cli.profiles import create_profile
        for name in ['alpha','beta']:create_profile(name,no_alias=True,no_skills=True)
        from gate import register
        from hermes_cli.plugins import PluginContext,PluginManager
        from hermes_cli.plugins_manifest import PluginManifest
        register(PluginContext(PluginManifest(name='hejo',kind='platform',source='user'),PluginManager()))
        from gate.adapter import HejoAdapter
        from gate.room_catalog import RoomCatalogUnsupported
        from gate.room_delegation import ItemKind
        from gate.tests.support import use_fixture_ingress
        from gateway.config import PlatformConfig,GatewayConfig
        from gateway.authz_mixin import GatewayAuthorizationMixin
        membership = '--membership' in sys.argv
        gate=HejoAdapter(PlatformConfig(enabled=True,extra={'listen':['127.0.0.1'],'port':0,'room_membership_writes':membership}))
        gate.employees=lambda:[dict(id=i,name='직원 '+n,aliases=[alias],avatar=None) for i,n,alias in [('alpha','A','first'),('beta','B','second'),('default','C','outside')]]
        seen=[]
        room_saves = []
        room_save_ids = []
        room_save_members = []
        role_requests = []
        handle_room = gate.room_command
        fixture = Path(directory)
        catalog_scopes = []
        original_scopes = []

        async def workshop_originals(room_id, kinds):
            original_scopes.append((room_id, kinds))
            if gate.journal.rooms[room_id]["title"] != "새 보조 작업실":
                raise RoomCatalogUnsupported
            original = "replacement-guide-fixture" if (fixture / "replace-original-fixture").exists() else "workshop-guide-fixture"
            return {ItemKind.GUIDEBOOK: {original: "검토용 원본"}}

        gate.workshop_originals = workshop_originals

        async def catalog(room_id, employee, thread):
            post = next(row for row in gate.journal.records if row["type"] == "message"
                        and row.get("room") == room_id and row["thread"] == thread and row["role"] == "owner")
            catalog_scopes.append((room_id, employee, thread, post["text"]))
            if gate.journal.rooms[room_id]["title"] == "함께 일하는 방":
                if post["text"] == "@first single":
                    return [{"kind": "guidebook", "id": "guide-a", "title": "둘째 스레드 지침"}]
                checkpoint = "catalog-delete" if post["text"] == "@outside ignored" else "catalog"
                (fixture / f"{checkpoint}-held").touch()
                try:
                    while not (fixture / f"{checkpoint}-release").exists():
                        await asyncio.sleep(0.01)
                finally:
                    (fixture / f"{checkpoint}-finished").touch()
                return [{"kind": "tool", "id": "tool-a", "title": "첫째 스레드 도구"}]
            if (fixture / "catalog-error").exists():
                raise RuntimeError("isolated provider failure")
            entries = [{"kind": "guidebook", "id": "guide-b", "title": "공통 지침"}]
            if employee == "alpha" and not (fixture / "catalog-revoke").exists():
                entries.append({"kind": "tool", "id": "tool-b", "title": "정리 도구"})
            return entries

        async def register_catalog():
            while not (fixture / "catalog-enable").exists():
                await asyncio.sleep(0.01)
            gate.room_catalog = catalog
            (fixture / "catalog-ready").touch()

        async def record_room_command(frame, conn):
            if frame['type'] == 'room_save':
                room_saves.append((frame['title'], frame['lead'], frame.get('description')))
                room_save_ids.append(frame.get('id'))
                room_save_members.append(frame['members'])
            await handle_room(frame, conn)

        gate.room_command = record_room_command

        class Runner(GatewayAuthorizationMixin):
            def __init__(self):self.config=GatewayConfig();self.adapters={gate.platform:gate}
            async def handle(self,event):
                assert self._is_user_authorized(event.source)
                seen.append((event.source.profile,event.text))
                if event.channel_context:
                    role_requests.append((event.source.chat_id, event.text, event.channel_context))
                await gate.send_typing(event.source.chat_id,{'hermes_profile':event.source.profile,'thread_id':event.source.thread_id})
                await gate.send(event.source.chat_id,'답 '+event.source.profile,metadata={'hermes_profile':event.source.profile,'thread_id':event.source.thread_id})
                await gate.stop_typing(event.source.chat_id,{'hermes_profile':event.source.profile})
        use_fixture_ingress(gate)
        gate.set_message_handler(Runner().handle);assert await gate.connect()
        registration = asyncio.create_task(register_catalog())
        try:
            base = f"http://127.0.0.1:{gate.server.port}"
            async with ClientSession() as http:
                async with http.get(base + "/v1/rooms/missing/threads/missing/shelf/alpha") as response:
                    assert response.status == 401
            app_home=str(Path(directory)/'app')
            if membership:
                flags = ['--membership']
            else:
                _, second_token = gate.auth.pair(gate.auth.pair_code(), 'second fixture device')
                flags = [second_token]
            process=await asyncio.create_subprocess_exec(str(Path(sys.argv[1]).resolve()),'--rooms-network',app_home,f'127.0.0.1:{gate.server.port}',gate.auth.pair_code(),*flags)
            try:code=await asyncio.wait_for(process.wait(),90)
            except BaseException:
                process.kill();await process.wait();raise
            assert code==0,code
            if membership:
                assert [(profile, text.rsplit('\n', 1)[-1]) for profile, text in seen] == [
                    ('alpha','first'), ('beta','@second joined'), ('beta','@first removed')], seen
                assert len(gate.journal.rooms) == 1
                room = next(iter(gate.journal.rooms.values()))
                assert not room['archived'] and room['members'] == ["beta"] and room['lead'] == "beta"
                assert room["description"] == "시험 역할"
                assert [members for members in room_save_members] == [
                    ["alpha"], ["alpha", "beta"], ["beta"], ["beta"],
                ]
                assert len([r for r in gate.journal.records if r['type'] == 'message']) == 6
                print('ROOM_MEMBERSHIP_GATE_APP_PASS')
                return
            expected=[('beta','ordinary'),('alpha','@first single'),('alpha','@first @second both'),('beta','@first @second both'),('beta','@outside ignored'),('alpha','@직원 A face'),('beta','@직원 B explicit'),('beta','default'),('alpha','@직원 A alias'),('beta','@직원 C outside'),('alpha','@직원 A @직원 B both'),('beta','@직원 A @직원 B both'),('alpha','@직원 A')]
            expected.append(('beta','보존할 방'))
            assert seen==expected,(seen,expected)
            assert room_saves[:7] == [
                ('함께', 'beta', None),
                ('함께', 'beta', '최신 작업 지침'),
                ('함께', 'alpha', None),
                ('이름만 바꾼 방', 'alpha', None),
                ('이름만 바꾼 방', 'alpha', ''),
                ('함께', 'alpha', None),
                ('함께', 'beta', None),
            ], room_saves
            assert room_saves[7:] == [
                ('새 작업실', 'beta', None),
                ('함께 일하는 방', 'beta', None),
                ('보조 작업실', 'alpha', '기존 보조 역할'),
                ('새 보조 작업실', 'alpha', '완료한 항목을 한글로 정리한다.'),
                ('새 보조 작업실', 'alpha', None),
                ('새 보조 작업실', 'beta', None),
                ('새 보조 작업실', 'beta', None),
                ('새 보조 작업실', 'beta', '둘째 기기에서 바꾼 업무 지침'),
            ], room_saves
            assert len(gate.journal.deleted_rooms)==1
            assert len([r for r in gate.journal.records if r['type']=='room_delete'])==1
            posts = [r for r in gate.journal.records if r['type']=='message']
            assert posts and all(gate.journal.hidden(r) == (r['room'] in gate.journal.deleted_rooms) for r in posts)
            kept = [r for r in posts if not gate.journal.hidden(r)]
            assert len(kept) == 2 and any(r['text'] == '보존할 방' for r in kept)
            assert list(gate.journal.rooms) == [kept[0]['room']]
            edited = gate.journal.rooms[kept[0]['room']]
            assert {room for room, _, _, _ in catalog_scopes} == {edited['id'], *gate.journal.deleted_rooms}
            assert {employee for room, employee, _, _ in catalog_scopes if room == edited['id']} == {"alpha", "beta"}
            original_room = next(iter(gate.journal.deleted_rooms))
            assert original_scopes == [(original_room, frozenset({ItemKind.GUIDEBOOK}))] + [
                (edited["id"], frozenset({ItemKind.GUIDEBOOK})),
            ] * 2, original_scopes
            alpha_threads = {text: thread for room, employee, thread, text in catalog_scopes
                             if room == original_room and employee == "alpha"}
            assert alpha_threads.keys() == {"ordinary", "@first single", "@outside ignored"}
            assert len(set(alpha_threads.values())) == 3
            assert gate.journal.deleted(original_room, alpha_threads["@outside ignored"])
            assert room_save_ids[7:] == [next(iter(gate.journal.deleted_rooms))] * 2 + [None] + [edited['id']] * 5
            assert room_save_members[-4:] == [
                ['alpha', 'beta', 'default'], ['alpha', 'beta', 'default'], ['alpha', 'beta'],
                ['alpha', 'beta'],
            ]
            roster_history = [
                (row['room']['members'], row['room']['lead']) for row in gate.journal.records
                if row['type'] == 'room' and row['room']['id'] == edited['id']
            ]
            roster_changes = [state for state, _ in groupby(roster_history)]
            assert roster_changes == [
                (['alpha', 'beta'], 'alpha'),
                (['alpha', 'beta', 'default'], 'alpha'),
                (['alpha', 'beta', 'default'], 'beta'),
                (['alpha', 'beta'], 'beta'),
            ], roster_changes
            assert edited['title'] == '새 보조 작업실' and edited['description'] == '저장한 원본 권한으로 계속 작업한다.'
            assert role_requests == [
                ('room:' + edited['id'], '보존할 방', '[방 역할]\n완료한 항목을 한글로 정리한다.'),
            ], role_requests
            assert gate.server.pictures.path('room', kept[0]['room']).is_file()
            assert not gate.server.pictures.path('room', next(iter(gate.journal.deleted_rooms))).exists()
            print('ROOM_SETTINGS_BASIC_INFORMATION_DELIVERY_PASS')
            print('ROOM_SETTINGS_ROSTER_JOURNAL_PASS')
            print('ROOM_SHELF_AUTH_SCOPE_AND_LOOPBACK_PASS')
            print('ROOMS_GATE_APP_FIXTURE_PASS',len(seen))
        finally:
            registration.cancel()
            await asyncio.gather(registration, return_exceptions=True)
            await gate.cancel_background_tasks()
            await gate.disconnect()
            from gateway.status import flush_runtime_status_async
            assert await flush_runtime_status_async()
if __name__=='__main__':asyncio.run(main())
