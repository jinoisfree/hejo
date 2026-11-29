"""HEJO-LINK-TALK: what the thread projection (the app's source of "waiting") says about a checklist question.

The delete checklist is posted after the owner's own sentence; the app shows a checklist only for a message the
projection calls waiting, so these cases pin what keeps it visible (red title -> `asked`) and what hides it."""
from types import SimpleNamespace

from gate.history_queries import assess

CONTEXT = SimpleNamespace(value=lambda key: None)
BUTTONS = [dict(id='b1', label='거절', kind='reply', style='default')]
CHECKLIST = dict(items=['업무 기록', '진단 기록'], selected=[], can_skip=True)


def employee(msg_id, text='질문', *, buttons=(), state='asked', checklist=None):
    return dict(msg_id=msg_id, role='employee', text=text, buttons=list(buttons), reply_state=state, checklist=checklist)


def owner(msg_id, text):
    return dict(msg_id=msg_id, role='owner', text=text, buttons=[], reply_state=None)


def waiting(lines):
    result, ids, _ = assess(lines, CONTEXT)
    return result['pendingID'], ids


def test_a_red_checklist_after_the_owners_sentence_is_the_waiting_question():
    lines = [employee('a1', buttons=BUTTONS), employee('a2', buttons=BUTTONS), owner('o1', '삭제해'),
             employee('c1', checklist=CHECKLIST, state='asked')]
    assert waiting(lines) == ('c1', {'c1'})


def test_a_yellow_checklist_is_not_waiting_so_the_app_would_not_draw_it():
    lines = [employee('a1', buttons=BUTTONS), owner('o1', '삭제해'), employee('c1', checklist=CHECKLIST, state='answered')]
    assert waiting(lines) == (None, set())


def test_cancelled_checklist_then_the_item_question_again_stays_the_waiting_question():
    lines = [employee('a1', buttons=BUTTONS), employee('a2', buttons=BUTTONS), owner('o1', '삭제해'),
             employee('c1', checklist=CHECKLIST), owner('o2', '건너뛰기'), employee('a1b', buttons=BUTTONS)]
    assert waiting(lines) == ('a1b', {'a1b'})
    # asking about the other item next: the first item's question has been answered by the sentence, the new
    # checklist is the only waiting question
    lines += [owner('o3', '다른 항목 삭제해'), employee('c2', checklist=CHECKLIST)]
    assert waiting(lines) == ('c2', {'c2'})


def test_after_the_owner_answers_the_checklist_nothing_is_waiting():
    lines = [owner('o1', '삭제해'), employee('c1', checklist=CHECKLIST), owner('o2', '선택: 업무 기록')]
    assert waiting(lines)[0] is None
