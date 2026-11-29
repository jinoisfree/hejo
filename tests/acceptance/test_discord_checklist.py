"""HEJO-LINK-TALK REQ-LT-07 (AT-LT-22~24): a checklist question in Discord is one multi-select menu plus 작성 and
건너뛰기. The ticked options live in the message itself (method A); the owner's answer goes into the thread as the
sentence the app sends for the same choice. Uses the same fake SDK and forum lab as the HEJO-BUTTONS door tests."""
import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from gate import discord as door
from test_buttons import projected, restart
from test_discord import client, discord_module as text_sdk, gate, named_roster, registered, pair, settled, transport
import itertools
from test_discord_buttons import View, buttons, discord_module, event as press_event, listener, messages  # noqa: F401  (fixtures)
from test_discord_follow import FollowHook, ForumPost, lab
from test_buttons import turns

pytestmark = pytest.mark.asyncio

interaction_ids = itertools.count(1000)


def event(*args, **kwargs):
    """A Discord interaction; every one has its own id, as in Discord."""
    interaction = press_event(*args, **kwargs)
    interaction.id = next(interaction_ids)
    return interaction


ITEMS = ['업무 기록', '원본 캘린더', '진단 기록']
CHECKLIST = {'items': ITEMS, 'selected': [], 'can_skip': True}


@pytest.fixture(autouse=True)
def select_sdk(discord_module):
    discord_module.ui.Select = SimpleNamespace
    discord_module.SelectOption = SimpleNamespace
    discord_module.ButtonStyle.secondary = 2
    return discord_module


async def asking(gate, lab, checklist=CHECKLIST, text='지울 것을 골라 주세요'):
    result = await gate.send('alpha', text, metadata={'thread_id': str(uuid.uuid4()), 'hejo_reply_state': 'asked',
                                                      'hejo_checklist': checklist})
    assert result.success
    await settled(gate)
    return result.message_id, messages(lab, result.message_id)[-1]


def parts(message):
    return {child.custom_id.rsplit(':', 1)[1]: child for row in message.components for child in row.children}


async def tick(lab, message, values, **extra):
    """The owner ticks options. Discord keeps the new state in the message (the door asked for it)."""
    press = event(parts(message)['sel'].custom_id, message, **extra)
    press.data['values'] = list(values)
    await listener(lab)(press)
    return press


def apply_edit(press, message):
    """Make the fake message what Discord would hold after the interaction response edited it."""
    view = press.response.edit_message.await_args.kwargs['view']
    message.components = [view]


async def test_at_lt_22_checklist_question_is_a_select_with_write_and_skip(gate, lab):
    q, message = await asking(gate, lab)
    tag = gate.discord.private()['pair']['tag']
    found = parts(message)
    select = found['sel']
    assert select.custom_id == f'hejo:{tag}:{q}:sel' and (select.min_values, select.max_values) == (0, 3)
    assert [(o.label, o.value, o.default) for o in select.options] == [(i, i, False) for i in ITEMS]
    assert [(found[k].label) for k in ('send', 'skip')] == ['작성', '건너뛰기']
    assert message.content == '지울 것을 골라 주세요'
    # an ordinary question keeps its buttons only
    waiting = await gate.send('alpha', '확인해 주세요', metadata={'thread_id': str(uuid.uuid4()), 'hejo_reply_state': 'asked'})
    await settled(gate)
    assert [b.label for b in buttons(messages(lab, waiting.message_id)[-1])] == ['○ 승인', '✕ 거절', '✎ 의견', '✓ 확인']


async def test_at_lt_22_a_question_that_cannot_skip_has_no_skip_button(gate, lab):
    q, message = await asking(gate, lab, checklist={'items': ITEMS[:1], 'selected': [], 'can_skip': False})
    assert set(parts(message)) == {'sel', 'send'}


async def test_at_lt_22_refreshing_a_message_with_a_select_neither_fails_nor_clears_the_choice(gate, lab, caplog):
    q, message = await asking(gate, lab)
    press = await tick(lab, message, ['업무 기록', '진단 기록'])
    apply_edit(press, message)
    for n in range(2):
        await lab.append('edit', q, text=f'다시 쓴 질문 {n}')
        await settled(gate)
    assert message.content == '다시 쓴 질문 1'
    assert [o.label for o in parts(message)['sel'].options if o.default] == ['업무 기록', '진단 기록']
    assert not [r for r in caplog.records if 'failed kind=' in r.getMessage()]


async def test_at_lt_23_two_ticks_then_write_puts_the_apps_sentence_in_the_thread(gate, lab, turns):
    q, message = await asking(gate, lab)
    head = gate.journal.head
    press = await tick(lab, message, ['진단 기록', '업무 기록'])          # any order: the question's order wins
    press.response.edit_message.assert_awaited_once()
    press.response.defer.assert_not_awaited()
    assert gate.journal.head == head                                       # ticking writes nothing
    apply_edit(press, message)
    send = event(parts(message)['send'].custom_id, message)
    await listener(lab)(send)
    send.response.defer.assert_awaited_once_with(ephemeral=True, thinking=True)
    send.followup.send.assert_awaited_once_with('보냈어요', ephemeral=True)
    await settled(gate)
    owner = [row for row in gate.journal.records if row.get('role') == 'owner']
    # the app's ThreadTools.answer: the ticked names in the question's order, joined by ", " after "선택: "
    assert [r['text'] for r in owner] == ['선택: ' + ', '.join(i for i in ITEMS if i in {'업무 기록', '진단 기록'})]
    assert owner[0]['client_msg_id'].startswith('discord:') and owner[0]['thread'] == projected(gate, q)['thread']
    assert projected(gate, q)['answer']['text'] == '선택: 업무 기록, 진단 기록' and projected(gate, q)['answer']['label'] is None
    assert message.content.endswith('답변함 · 디스코드에서') and not message.components
    assert turns.sink.await_count == 1                                     # one turn reaches the employee, like a typed answer


async def test_at_lt_23_the_choice_survives_a_restart_because_the_message_holds_it(gate, lab, turns):
    q, message = await asking(gate, lab)
    apply_edit(await tick(lab, message, ['원본 캘린더']), message)
    restart(gate)
    await lab.restart()
    await settled(gate)
    send = event(parts(message)['send'].custom_id, message)
    await listener(lab)(send)
    await settled(gate)
    assert [r['text'] for r in gate.journal.records if r.get('role') == 'owner'] == ['선택: 원본 캘린더']


async def test_at_lt_23_skip_sends_the_skip_word(gate, lab, turns):
    q, message = await asking(gate, lab)
    press = event(parts(message)['skip'].custom_id, message)
    await listener(lab)(press)
    await settled(gate)
    assert [r['text'] for r in gate.journal.records if r.get('role') == 'owner'] == ['건너뛰기']


async def test_at_lt_24_nothing_is_written_for_a_stranger_an_empty_choice_or_an_answered_question(gate, lab, turns):
    q, message = await asking(gate, lab)
    head = gate.journal.head
    stranger = event(parts(message)['send'].custom_id, message, user='stranger')
    await listener(lab)(stranger)
    stranger.response.send_message.assert_awaited_once_with('사장만 누를 수 있어요', ephemeral=True)
    for user in ('stranger',):
        tick_press = await tick(lab, message, ['업무 기록'], user=user)
        tick_press.response.send_message.assert_awaited_once_with('사장만 누를 수 있어요', ephemeral=True)
        tick_press.response.edit_message.assert_not_awaited()
    empty = event(parts(message)['send'].custom_id, message)
    await listener(lab)(empty)
    empty.response.send_message.assert_awaited_once_with('고른 것이 없어요. 항목을 고른 뒤 작성을 눌러 주세요', ephemeral=True)
    empty.response.defer.assert_not_awaited()
    assert gate.journal.head == head and turns.sink.await_count == 0
    # answered in the app (or here) first: the old message cannot answer again
    stale = SimpleNamespace(components=list(message.components), channel_id=message.channel_id, id=message.id)
    send_id = parts(message)['send'].custom_id
    await gate.receive(dict(employee='alpha', thread=projected(gate, q)['thread'], text='선택: 진단 기록', files=[],
                            client_msg_id='app-answer'), turns.conn)
    await settled(gate)
    count = len(gate.journal.records)
    late = event(send_id, stale)
    await listener(lab)(late)
    late.response.send_message.assert_awaited_once_with('지금은 처리할 수 없어요', ephemeral=True)
    assert len(gate.journal.records) == count


async def test_at_lt_24_a_double_press_writes_one_answer(gate, lab, turns):
    q, message = await asking(gate, lab)
    apply_edit(await tick(lab, message, ['업무 기록']), message)
    stale = SimpleNamespace(components=list(message.components), channel_id=message.channel_id, id=message.id)
    send_id = parts(message)['send'].custom_id
    await listener(lab)(event(send_id, message))
    await settled(gate)
    second = event(send_id, stale)
    await listener(lab)(second)
    second.response.send_message.assert_awaited_once_with('지금은 처리할 수 없어요', ephemeral=True)
    assert len([r for r in gate.journal.records if r.get('role') == 'owner']) == 1


async def test_at_lt_22_a_too_long_name_falls_back_to_the_app(gate, lab):
    q, message = await asking(gate, lab, checklist={'items': ['가' * 101], 'selected': [], 'can_skip': True})
    assert not message.components and '체크해 주세요' in message.content
