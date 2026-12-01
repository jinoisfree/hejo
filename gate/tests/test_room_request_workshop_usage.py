"""Isolated tool and guidebook work with durable usage receipts."""

import asyncio
from dataclasses import asdict, replace
import json
import sys

from aiohttp import ClientSession
import pytest

from gate import room_request_approvals as decisions
from gate.room_request_flow import Receipt, Status, UsageEvidence
from gate.tests.test_room_request_routes import (
    PUBLISHED, RUN, WORKSHOP, RoutesService, barrier, click, connect_owner, offer, receive, start_gate, until,
)


async def run_tool_asset(path, key, request, values):
    job = {"effect_key": key, "request": asdict(request), "values": values}
    child = await asyncio.create_subprocess_exec(
        sys.executable, str(path), stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
    )
    output, _ = await child.communicate(json.dumps(job).encode())
    assert child.returncode == 0
    return json.loads(output)


def read_guidebook_asset(path):
    heading, scope, version, *steps = (
        line for line in path.read_text(encoding="utf-8").splitlines() if line
    )
    item = decisions.MaterialRef(heading.removeprefix("# "), scope, version.removeprefix("판 "))
    return item, [line.split(". ", 1)[1] for line in steps]


def perform_guidebook_steps(steps, values):
    operations = {
        "trim": lambda values: [value.strip() for value in values],
        "deduplicate": lambda values: list(dict.fromkeys(values)),
        "sort": sorted,
        "reverse-sort": lambda values: sorted(values, reverse=True),
    }
    for step in steps:
        values = operations[step](values)
    return values


class WorkshopPerformer(RoutesService):
    def __init__(self, directory, scenario, *, pause=False):
        super().__init__((WORKSHOP,))
        self.directory = directory
        self.scenario = scenario
        self.pause = pause
        self.receipt_file = directory / "receipt.json"
        self.calls_file = directory / "runs.jsonl"
        self.retrieved = 0

    async def lookup(self, key):
        if self.receipt_file.exists():
            record = json.loads(self.receipt_file.read_text())
            if record["key"] == key:
                self.retrieved += 1
                return self.receipt(record)
        return await super().lookup(key)

    def receipt(self, record):
        use = record["usage"]
        evidence = None if use is None else UsageEvidence(
            use["effect_key"], decisions.Request(**use["request"]), decisions.MaterialRef(**use["item"]),
            use["result"] == self.expected_result,
        )
        return Receipt(Status.DONE, detail=self.result_detail, usage=evidence)

    async def record(self, key, observed, *, include_usage=True):
        with self.calls_file.open("a") as runs:
            runs.write(json.dumps(observed) + "\n")
        record = {"key": key, "usage": observed if include_usage else None}
        self.receipt_file.write_text(json.dumps(record))
        if self.pause:
            # Stop the gate after the receipt is persisted but before it arrives.
            await asyncio.Event().wait()
        return self.receipt(record)

    def observations(self):
        observed, = [json.loads(line) for line in self.calls_file.read_text().splitlines()]
        return observed


class ToolPerformer(WorkshopPerformer):
    expected_result = 16
    result_detail = "격리 도구 결과"

    @staticmethod
    def prepare_assets(directory):
        for filename, item in (
            ("approved.py", PUBLISHED),
            ("older.py", replace(PUBLISHED, version="sample-tool-1")),
        ):
            (directory / filename).write_text(
                "import json, sys\n"
                "job = json.load(sys.stdin)\n"
                f"item = {asdict(item)!r}\n"
                "print(json.dumps(dict(effect_key=job['effect_key'], request=job['request'], "
                "item=item, result=sum(job['values']))))\n"
            )

    async def run_workshop(self, key, request, item):
        assert item == PUBLISHED
        older = self.scenario == "wrong-version"
        if self.scenario == "wrong-employee":
            request = replace(request, employee_id="beta")
        if self.scenario == "wrong-request":
            request = replace(request, id="sample-other-request")
        observed_key = "sample-other-effect" if self.scenario == "wrong-effect" else key
        values = [7, 8] if self.scenario == "wrong-result" else [7, 9]
        tool = self.directory / ("older.py" if older else "approved.py")
        observed = await run_tool_asset(tool, observed_key, request, values)
        return await self.record(key, observed, include_usage=self.scenario != "missing")


class GuidebookPerformer(WorkshopPerformer):
    published_item = decisions.MaterialRef("sample-guidebook", "명단 정리 절차", "sample-guide-2")
    expected_result = ["alpha", "beta", "gamma"]
    result_detail = "격리 가이드북 수행 결과"

    @classmethod
    def prepare_assets(cls, directory):
        for filename, version, procedure in (
            ("approved.md", cls.published_item.version, "1. trim\n2. deduplicate\n3. sort"),
            ("older.md", "sample-guide-1", "1. trim\n2. sort\n3. deduplicate"),
        ):
            (directory / filename).write_text(
                f"# {cls.published_item.id}\n\n{cls.published_item.scope}\n판 {version}\n\n{procedure}\n",
                encoding="utf-8",
            )

    async def run_workshop(self, key, request, item):
        assert item == self.published_item
        filename = "older.md" if self.scenario == "wrong-version" else "approved.md"
        observed, steps = read_guidebook_asset(self.directory / filename)
        selected = {
            "source": filename, "effect_key": key, "request": asdict(request),
            "item": asdict(observed),
        }
        with (self.directory / "guidebook-reads.jsonl").open("a") as reads:
            reads.write(json.dumps(selected) + "\n")
        result = None
        if self.scenario != "read-only":
            values = [" gamma ", " beta", "alpha ", "gamma"]
            if self.scenario == "wrong-result":
                values = [" gamma ", " beta", "gamma"]
            result = perform_guidebook_steps(steps, values)
            with (self.directory / "guidebook-results.jsonl").open("a") as results:
                results.write(json.dumps({"effect_key": key, "steps": steps, "result": result}) + "\n")
        return await self.record(key, {**selected, "result": result})

    def assert_procedure(self, observed):
        reads = self.directory / "guidebook-reads.jsonl"
        assert [json.loads(line) for line in reads.read_text().splitlines()] == [
            {field: value for field, value in observed.items() if field != "result"}
        ]
        results = self.directory / "guidebook-results.jsonl"
        if self.scenario == "read-only":
            assert observed["result"] is None and not results.exists()
            return 0
        execution, = [json.loads(line) for line in results.read_text().splitlines()]
        steps = ["trim", "sort", "deduplicate"] if self.scenario == "wrong-version" else ["trim", "deduplicate", "sort"]
        expected = ["beta", "gamma"] if self.scenario == "wrong-result" else self.expected_result
        assert execution == {"effect_key": observed["effect_key"], "steps": steps, "result": expected}
        assert observed["result"] == execution["result"]
        return 1


@pytest.mark.asyncio
@pytest.mark.parametrize("replay", [False, True], ids=["immediate", "restarted"])
@pytest.mark.parametrize(("performer", "scenario"), [
    *(pytest.param(ToolPerformer, scenario, id=f"tool-{scenario}") for scenario in (
        "correct", "missing", "wrong-version", "wrong-employee", "wrong-request", "wrong-effect", "wrong-result",
    )),
    *(pytest.param(GuidebookPerformer, scenario, id=f"guidebook-{scenario}") for scenario in (
        "correct", "read-only", "wrong-version", "wrong-result",
    )),
])
async def test_workshop_use_must_match_the_approved_execution(registered, monkeypatch, tmp_path, performer, scenario, replay):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    performer.prepare_assets(tmp_path)
    service = performer(tmp_path, scenario, pause=replay)
    gate = await start_gate(service, manual=False)
    async with ClientSession(trust_env=False) as session:
        try:
            owner, welcome = await connect_owner(session, gate)
            room, thread, request = await offer(owner)
            first = await receive(owner, lambda frame: bool(frame.get("buttons")))
            await click(owner, first)
            second = await receive(owner, lambda frame: bool(frame.get("buttons")) and frame["msg_id"] != first["msg_id"])
            assert gate.room_requests._latest(request)["state"]["prepared_workshop_item"] == asdict(service.published_item)
            assert not service.calls_file.exists()
            await click(owner, second)
            await until(service.receipt_file.exists)
            if replay:
                assert gate.room_requests._latest(request)["state"]["phase"] == "running_original"
                await gate.disconnect()
                service = performer(tmp_path, scenario)
                gate = await start_gate(service, manual=False)
                assert service.retrieved >= 1 and service.calls == []
                owner, _ = await connect_owner(session, gate, token=welcome["token"])
            else:
                await until(lambda: not gate.room_requests._drivers)
                assert service.calls.count((RUN, None)) == 1

            await click(owner, second)
            await barrier(owner)
            await gate.room_requests.recover()
            expected_phase = "finished" if scenario == "correct" else "awaiting_outcome"
            assert gate.room_requests._latest(request)["state"]["phase"] == expected_phase
            reports = [row for row in gate.journal.records if "원래 업무가 완료" in row.get("text", "")]
            assert [(report["room"], report["thread"]) for report in reports] == (
                [(room, thread)] if scenario == "correct" else []
            )
            observed = service.observations()
            item = asdict(service.published_item)
            if scenario == "wrong-version":
                item["version"] = "sample-guide-1" if performer is GuidebookPerformer else "sample-tool-1"
            assert observed["item"] == item
            assert (observed["request"]["room_id"], observed["request"]["thread_id"]) == (room, thread)
            assert observed["request"]["employee_id"] == ("beta" if scenario == "wrong-employee" else "alpha")
            assert observed["request"]["id"] == ("sample-other-request" if scenario == "wrong-request" else request)
            if isinstance(service, GuidebookPerformer):
                assert observed["source"] == ("older.md" if scenario == "wrong-version" else "approved.md")
                executions = service.assert_procedure(observed)
                await owner.send_json({"v": 1, "type": "sync", "id": "sample-guidebook-sync", "since": second["seq"]})
                replayed_reports = []
                while (frame := await receive(owner, lambda _: True))["type"] != "sync_done":
                    if "원래 업무가 완료" in frame.get("text", ""):
                        replayed_reports.append((frame["msg_id"], frame["room"], frame["thread"]))
                assert replayed_reports == [(row["msg_id"], row["room"], row["thread"]) for row in reports]
            else:
                executions = 1
            print(f"AT_RW_10 item={item['id']} mode={'restarted' if replay else 'immediate'} receipt={scenario} "
                  f"reports={len(reports)} executions={executions} duplicate-executions=0")

            if scenario == "missing":
                record = json.loads(service.receipt_file.read_text())
                record["usage"] = observed
                service.receipt_file.write_text(json.dumps(record))
                await gate.room_requests.recover()
                assert gate.room_requests._latest(request)["state"]["phase"] == "finished"
                reports = [row for row in gate.journal.records if "원래 업무가 완료" in row.get("text", "")]
                assert [(report["room"], report["thread"]) for report in reports] == [(room, thread)]
                assert len(service.calls_file.read_text().splitlines()) == 1
        finally:
            await gate.disconnect()
