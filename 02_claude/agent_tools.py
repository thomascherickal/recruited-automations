"""Chapter 2: the Guarded Agent's tools, sandbox and action parser.

Paths are always reported with forward slashes, on Windows too, so prompts,
logs and tests read the same on every operating system.
"""
import json
import pathlib

MAX_CHARS = 4000
READ_ONLY = ("list_files", "read_file", "search")
TOOL_HELP = (
    "Tools (read-only):\n"
    "- list_files(): names of the files you may read\n"
    "- read_file(path): text of one file\n"
    "- search(term): files that contain the term\n"
    'Reply with ONE JSON object: {"tool": NAME, "args": {...}} to use a tool, '
    'or {"final": "your answer"} when you are done.'
)


def relative_posix(path, root):
    """`path` relative to `root`, with forward slashes on every operating system."""
    return path.relative_to(root).as_posix()


class Sandbox:
    """Resolves paths and refuses anything outside one root folder, or on the exclude list."""

    def __init__(self, root, exclude=()):
        self.root = pathlib.Path(root).resolve()
        self.exclude = {pathlib.Path(p).resolve() for p in exclude}

    def resolve(self, path):
        target = (self.root / path).resolve()
        if target != self.root and self.root not in target.parents:
            raise PermissionError(f"{path} is outside the sandbox")
        if target in self.exclude:
            raise PermissionError(f"{path} is the agent's own audit log")
        return target

    def list_files(self):
        return sorted(relative_posix(p, self.root) for p in self.root.rglob("*")
                      if p.is_file() and p.resolve() not in self.exclude)

    def read_file(self, path):
        target = self.resolve(path)
        if target.is_dir():  # Windows raises PermissionError here, Linux and macOS IsADirectoryError
            raise IsADirectoryError(f"{path} is a folder, not a file")
        return target.read_text(encoding="utf-8", errors="replace")[:MAX_CHARS]

    def search(self, term):
        return [f for f in self.list_files() if term.lower() in self.read_file(f).lower()]


def parse_action(reply):
    """Turn a model reply into an action dict. Anything that is not an action is a final answer."""
    start, end = reply.find("{"), reply.rfind("}")
    if start != -1 and end > start:
        try:
            action = json.loads(reply[start:end + 1])
        except json.JSONDecodeError:
            action = None
        if isinstance(action, dict) and ("tool" in action or "final" in action):
            return action
    return {"final": reply.strip()}
