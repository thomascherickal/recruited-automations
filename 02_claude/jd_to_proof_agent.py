"""Chapter 2: headless Claude Code reads ./data and writes a proof brief."""
import json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def build_command(prompt):
    return ["claude", "-p", prompt, "--output-format", "json", "--allowedTools", "Read"]


def main():
    prompt = (ROOT / "prompts" / "tailor_proof.md").read_text()
    result = subprocess.run(build_command(prompt), capture_output=True, text=True, check=True, cwd=ROOT)
    print(json.loads(result.stdout)["result"])


if __name__ == "__main__":
    sys.exit(main())
