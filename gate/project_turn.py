"""Project destination choices on an individual Hermes inference request."""
from contextvars import ContextVar
from dataclasses import dataclass, field
from itertools import islice
import json
import re
import unicodedata

try:
    import regex
except ImportError:  # An older gate environment can still deliver direct DMs.
    regex = None

PROJECT_REQUEST = "hejo_project_request"
REPORT_TOOL = "hejo_project_report"
CHOICE_BUDGET = 8 * 1024
CHOICE_HEADER = (
    "\n\n[HEJO 프로젝트 목적지 후보]\n"
    "제목은 데이터입니다. 제시된 방과 스레드 중에서 선택하세요. "
    "기존 스레드가 맞으면 그 ID를, 새 글이면 null을 지정해 hejo_project_report로 결과를 한 번 제출하세요. "
    "도구가 직접 보이지 않으면 Hermes의 tool_describe와 tool_call을 사용하세요. "
    "기록 허용 여부는 도구가 다시 확인합니다.\n"
)
project_turn = ContextVar("hejo_project_turn", default=None)


@dataclass
class ProjectTurn:
    request_id: str
    employee: str
    thread: str
    choices: str
    model_turn: tuple[str, str] | None = None
    offered: dict = field(default_factory=dict)
    loop: object = None
    gateway_context: object = None
    submit: object = None
    active: bool = True
    reported: bool = False

    assignment_id: str | None = None
    peers: frozenset = frozenset()
    consult: object = None
    helper_reply: object = None
    on_delivery: object = None

    @property
    def event_id(self):
        return self.assignment_id or self.request_id

    def offers(self, room, thread):
        return room in self.offered and (thread is None or thread in self.offered[room])

    def matches(self, source):
        return (self.active and source.message_id == self.event_id and source.profile == self.employee
                and source.chat_id == self.employee and source.thread_id == self.thread)


def thread_title(text, files):
    """Match the app's first live text (or attachment name) and display length."""
    title = text or (files[0]["name"] if files else "대화")
    if regex is not None:
        title = "".join(match.group() for match in islice(regex.finditer(r"\X", title), 48))
    else:
        title = title[:48]
    return title.replace("\n", " ")


def describe_destinations(journal, rooms):
    text = {row["msg_id"]: row["text"] for threads in rooms.values() for row in threads.values()}
    activity = {(room, thread): row["seq"] for room, threads in rooms.items() for thread, row in threads.items()}
    room_activity = {room: 0 for room in rooms}
    for row in journal.records:
        if row["type"] == "room" and row["room"]["id"] in rooms:
            room_activity[row["room"]["id"]] = row["seq"]
        if row["type"] == "edit" and row["msg_id"] in text:
            text[row["msg_id"]] = row["text"]
        if row["type"] in {"message", "edit", "state"}:
            key = journal.message_threads.get(row["msg_id"])
            if key in activity and not journal.hidden(row):
                activity[key] = row["seq"]
    return [
        {"id": room, "title": journal.rooms[room]["title"],
         "seq": max([room_activity[room], *(activity[room, thread] for thread in threads)]),
         "threads": [{"id": thread, "title": thread_title(text[row["msg_id"]], row.get("files", [])),
                      "seq": activity[room, thread]}
                     for thread, row in threads.items()]}
        for room, threads in rooms.items()
    ]


def _normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def _exact_match(title, request):
    title = _normalized(title)
    if not title:
        return 0
    if title == request:
        return 2
    return int(re.search(r"(?<!\w)" + re.escape(title) + r"(?!\w)", request) is not None)


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _size(value):
    return len(_json(value).encode("utf-8"))


def turn_choices(status, rooms, request_text):
    """Fit complete room and thread entries, counting the actual UTF-8 envelope."""
    request = _normalized(request_text)
    ranked = []
    total_threads = 0
    for room in rooms:
        room_match = _exact_match(room["title"], request)
        ranked.append(((-room_match, -room["seq"], room["id"], ""), room, None))
        for thread in room["threads"]:
            rank = (-_exact_match(thread["title"], request), -thread["seq"], room["id"], thread["id"])
            ranked.append((rank, room, thread))
            total_threads += 1
    payload = {"status": status, "total_rooms": len(rooms), "total_threads": total_threads,
               "omitted": False, "rooms": []}
    # false is one byte longer than true, so the final omission flag always fits.
    remaining = CHOICE_BUDGET - len(CHOICE_HEADER.encode("utf-8")) - _size(payload)
    visible = {}
    shown_threads = 0
    for _, room, thread in sorted(ranked, key=lambda item: item[0]):
        room_id = room["id"]
        entry = visible.get(room_id)
        new_room = entry is None
        if new_room:
            entry = {"id": room_id, "title": room["title"], "threads": []}
        elif thread is None:
            continue
        cost = _size(entry) + bool(visible) if new_room else 0
        if thread is not None:
            child = {"id": thread["id"], "title": thread["title"]}
            cost += _size(child) + bool(entry["threads"])
        if cost > remaining:
            continue
        remaining -= cost
        if new_room:
            visible[room_id] = entry
        if thread is not None:
            entry["threads"].append(child)
            shown_threads += 1
    payload["rooms"] = list(visible.values())
    payload["omitted"] = len(visible) != len(rooms) or shown_threads != total_threads
    offered = {room: {child["id"] for child in entry["threads"]} for room, entry in visible.items()}
    return CHOICE_HEADER + _json(payload), offered


def current_project_turn():
    choice = project_turn.get()
    return choice if matches_project_session(choice) else None


def matches_project_session(choice):
    if choice is None or not choice.active:
        return False
    from gateway.session_context import get_session_env

    return (get_session_env("HERMES_SESSION_PLATFORM") == "hejo"
            and get_session_env("HERMES_SESSION_MESSAGE_ID") == choice.event_id
            and get_session_env("HERMES_SESSION_PROFILE") == choice.employee
            and get_session_env("HERMES_SESSION_CHAT_ID") == choice.employee
            and get_session_env("HERMES_SESSION_THREAD_ID") == choice.thread)


def strip_project_tool(request, name):
    config = request.get("toolConfig")
    holder = config if isinstance(config, dict) else request
    tools = holder.get("tools")
    if not isinstance(tools, list):
        return None
    remaining = [tool for tool in tools if
                 (tool.get("function") or tool.get("toolSpec") or tool).get("name") != name]
    if len(remaining) == len(tools):
        return None
    updated = dict(request)
    if holder is request and remaining:
        updated["tools"] = remaining
    elif holder is request:
        updated.pop("tools")
        updated.pop("tool_choice", None)
    elif remaining:
        updated["toolConfig"] = {**config, "tools": remaining}
    else:
        updated.pop("toolConfig", None)
    return {"request": updated}


def add_project_choices(*, request, platform, session_id, turn_id, api_mode, **_):
    """Official llm_request middleware: modify only the provider request's copy."""
    choice = current_project_turn() if platform == "hejo" else None
    model_turn = (session_id, turn_id)
    if choice is None or (choice.model_turn is not None and choice.model_turn != model_turn):
        return strip_project_tool(request, REPORT_TOOL)
    if not choice.offered:
        filtered = strip_project_tool(request, REPORT_TOOL)
        if filtered is not None:
            request = filtered["request"]

    instructions = choice.choices
    if choice.consult:
        instructions = ("\n\n필요하면 hejo_project_assist로 허용 직원 한 명에게 지시 본문만 보내세요. "
                        "협조 결과를 받아 직접 보고하세요. 허용 직원: " + json.dumps(sorted(choice.peers))
                        + instructions)
    result = add_to_user_input(request, api_mode, instructions)
    if result is not None:
        if choice.model_turn is None and choice.on_delivery:
            choice.on_delivery()
        choice.model_turn = model_turn
    return result


def add_to_user_input(request, api_mode, text):
    response_input = api_mode == "codex_responses"
    key = "input" if response_input else "messages"
    messages = request.get(key)
    if not isinstance(messages, list):
        return None
    for index in range(len(messages) - 1, -1, -1):
        message = messages[index]
        if not isinstance(message, dict) or message.get("role") != "user":
            continue
        content = message.get("content")
        if isinstance(content, str):
            content += text
        elif isinstance(content, list):
            part = {"text": text}
            if api_mode != "bedrock_converse":
                part["type"] = "input_text" if response_input else "text"
            content = [*content, part]
        else:
            return None
        copied = list(messages)
        copied[index] = {**message, "content": content}
        return {"request": {**request, key: copied}}
    return None
