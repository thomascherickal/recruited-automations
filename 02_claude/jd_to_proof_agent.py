"""Chapter 2: headless Claude Code reads ./data and writes a proof brief."""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def build_command(prompt):
    # shutil.which finds claude.cmd on Windows and the plain binary on Linux, macOS and ChromeOS
    claude = shutil.which("claude") or "claude"
    return [claude, "-p", prompt, "--output-format", "json", "--allowedTools", "Read"]


def main(argv=None):
    argparse.ArgumentParser(description="Ask headless Claude Code for a proof brief from ./data.").parse_args(argv)
    prompt = (ROOT / "prompts" / "tailor_proof.md").read_text(encoding="utf-8")
    result = subprocess.run(build_command(prompt), capture_output=True, text=True, encoding="utf-8",
                            check=True, cwd=ROOT)
    print(json.loads(result.stdout)["result"])


if __name__ == "__main__":
    sys.exit(main())
