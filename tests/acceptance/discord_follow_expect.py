"""HEJO-DISCORD-FOLLOW AC-18 expected values, computed independently of gate/discord.py.

Reads a copy of the shared hejo folder (journal/*.jsonl, discord/sent.jsonl,
discord/channels.json) and prints, as JSON, the Discord posts the startup
reconcile must delete and the door-sent message ids it must remove from posts
that stay. Definitions follow spec.md section 2:

- mapped messages of post P: sent.jsonl lines of the current tag with post == P,
  plus journal owner messages whose client_msg_id is discord:{tag}:{ch}:P:{id}.
- deleted message: a message delete record (scope != thread) for that msg_id, or a
  thread delete record (scope == thread) for its thread. Room deletion alone and
  msg_ids missing from the journal do not count.

Usage: python3 discord_follow_expect.py <copied shared/hejo folder>
Output never goes to logs; keep it in the private ops folder.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path


def expected(root):
    root = Path(root)
    rows = []
    for path in sorted((root / 'journal').glob('*.jsonl')):
        for line in path.read_text().splitlines():
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    tag = json.loads((root / 'discord' / 'channels.json').read_text())['tag']
    deleted_messages = {r['msg_id'] for r in rows if r.get('type') == 'delete' and r.get('scope') != 'thread'}
    deleted_threads = {(r['room'], r['thread']) for r in rows if r.get('type') == 'delete' and r.get('scope') == 'thread'}
    thread_of = {r['msg_id']: (r.get('room', r['employee']), r['thread']) for r in rows if r.get('type') == 'message'}

    def deleted(msg_id):
        return msg_id in deleted_messages or thread_of.get(msg_id) in deleted_threads

    door, owner = defaultdict(set), defaultdict(set)
    for line in (root / 'discord' / 'sent.jsonl').read_text().splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get('tag') == tag:
            door[row['post']].add(row['msg_id'])
    for r in rows:
        parts = r.get('client_msg_id', '').split(':') if r.get('type') == 'message' else []
        if len(parts) == 5 and parts[:2] == ['discord', tag]:
            owner[parts[3]].add(r['msg_id'])
    posts = set(door) | set(owner)
    remove_posts = sorted(p for p in posts if all(deleted(m) for m in door[p] | owner[p]))
    remove_messages = {p: sorted(m for m in door[p] if deleted(m))
                       for p in sorted(posts) if p not in remove_posts and any(deleted(m) for m in door[p])}
    return {'through_seq': max((r.get('seq', 0) for r in rows), default=0),
            'remove_posts': remove_posts, 'remove_messages': remove_messages,
            'counts': {'posts': len(posts), 'remove_posts': len(remove_posts),
                       'partial_posts': len(remove_messages),
                       'remove_message_ids': sum(len(v) for v in remove_messages.values())}}


if __name__ == '__main__':
    json.dump(expected(sys.argv[1]), sys.stdout, ensure_ascii=False, indent=1)
    print()
