"""Chapter 2 automation: the Guarded Agent.

A small tool-using agent loop that works with any provider behind llm.call().
The model answers with one JSON action at a time:

    {"tool": "read_file", "args": {"path": "jd.txt"}}   or   {"final": "..."}

Every guardrail from the chapter is built in: read-only tools, a sandbox
folder, an allowlist, a step cap and an audit log of every action. The tools
and the sandbox live in agent_tools.py, next to this file.
"""
import argparse
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import llm
from agent_tools import MAX_CHARS, READ_ONLY, TOOL_HELP, Sandbox, parse_action  # noqa: F401


def run_agent(task, root, model_fn=None, provider=None, max_steps=6, allowed=READ_ONLY, log_path=None):
    if model_fn is None:
        model_fn = lambda prompt: llm.call(prompt, provider=provider)  # noqa: E731
    box = Sandbox(root, exclude=[log_path] if log_path else ())
    transcript, log = [], []

    def record(entry):
        entry["at"] = round(time.time(), 3)
        log.append(entry)
        if log_path:
            path = pathlib.Path(log_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry) + "\n")

    for step in range(1, max_steps + 1):
        prompt = f"TASK: {task}\n\n{TOOL_HELP}\n\nSo far:\n" + ("\n".join(transcript) or "(nothing yet)")
        action = parse_action(model_fn(prompt))
        if "final" in action:
            record({"step": step, "final": action["final"]})
            return {"final": action["final"], "steps": step, "stopped": "final", "log": log}
        tool, args = action["tool"], action.get("args") or {}
        if tool not in allowed:
            result = f"DENIED: {tool} is not on the allowlist {list(allowed)}"
        elif tool not in READ_ONLY:
            result = f"ERROR: unknown tool {tool}"
        else:
            try:
                result = getattr(box, tool)(**args)
            except PermissionError as exc:
                result = f"DENIED: {exc}"
            except (OSError, TypeError) as exc:
                result = f"ERROR: {exc}"
        record({"step": step, "tool": tool, "args": args, "result": str(result)[:200]})
        transcript.append(f"{tool}({json.dumps(args)}) -> {json.dumps(result)[:MAX_CHARS]}")
    record({"step": max_steps, "stopped": "max_steps"})
    return {"final": None, "steps": max_steps, "stopped": "max_steps", "log": log}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run a read-only, sandboxed agent on one task.")
    ap.add_argument("task")
    ap.add_argument("--root", default="data", help="The only folder the agent may read")
    ap.add_argument("--provider")
    ap.add_argument("--max-steps", type=int, default=6)
    ap.add_argument("--log", default="drafts/agent-log.jsonl")
    a = ap.parse_args(argv)
    out = run_agent(a.task, a.root, provider=a.provider, max_steps=a.max_steps, log_path=a.log)
    print(json.dumps({k: out[k] for k in ("final", "steps", "stopped")}, indent=2))
    return 0 if out["stopped"] == "final" else 1


if __name__ == "__main__":
    sys.exit(main())
