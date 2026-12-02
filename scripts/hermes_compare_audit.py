"""Audit Python writes in a single isolated comparison process."""
import json
import os
from pathlib import Path
import sys


def install(roots, journal, activation):
    protected = tuple(Path(root).resolve() for root in roots)
    forbidden_read_names = {"auth.json", "tokens.json"}
    single_path_events = {
        "os.mkdir", "os.remove", "os.rmdir", "os.chmod", "os.chown", "os.utime",
        "os.truncate", "os.setxattr", "os.removexattr", "os.mkfifo", "os.mknod",
    }

    def absolute(value, fd=None):
        if not isinstance(value, (str, bytes, os.PathLike)):
            return None
        path = Path(os.fsdecode(value))
        if fd not in (None, -1) and not path.is_absolute():
            # Unix directory descriptors can refer outside the child's cwd.
            path = Path(f"/dev/fd/{fd}").resolve() / path
        return path.resolve()

    def under(path, roots):
        return path is not None and any(path.is_relative_to(root) for root in roots)

    def audit(event, args):
        if event == "open":
            path = absolute(args[0])
            if path is None:
                return
            if under(path, protected[:1]) and (
                path.name.startswith(".env") or path.name.endswith(".env") or
                path.name in forbidden_read_names or ("token" in path.name.lower() and path.suffix in {".json", ".txt", ".yaml", ".toml"})
            ):
                raise PermissionError("comparison refuses operating secrets")
            if not args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
                return
            targets = (path,)
        elif event in {"os.rename", "os.link"}:
            targets = (absolute(args[0], args[2]), absolute(args[1], args[3]))
        elif event == "os.symlink":
            targets = (absolute(args[1], args[2]),)
        elif event in single_path_events:
            dir_fd = args[-1] if event in {"os.mkdir", "os.remove", "os.rmdir", "os.chmod", "os.chown", "os.utime", "os.mkfifo", "os.mknod"} else None
            targets = (absolute(args[0], dir_fd),)
        elif event == "sqlite3.connect":
            targets = (absolute(args[0]),)
        else:
            return
        if any(under(path, protected) for path in targets):
            with open(journal, "a", encoding="utf-8") as handle:
                handle.write(json.dumps({"event": event, "pid": os.getpid()}) + "\n")
            raise PermissionError("comparison refuses writes to Hermes home or source")

    sys.addaudithook(audit)
    Path(activation).touch()
