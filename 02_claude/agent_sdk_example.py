"""Chapter 2: the same job through the Claude Agent SDK. pip install claude-agent-sdk"""
import asyncio, pathlib
from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

ROOT = pathlib.Path(__file__).resolve().parent.parent


async def main():
    prompt = (ROOT / "prompts" / "tailor_proof.md").read_text(encoding="utf-8")
    options = ClaudeAgentOptions(allowed_tools=["Read"], cwd=str(ROOT))
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, ResultMessage):
            print(message.result)


if __name__ == "__main__":
    asyncio.run(main())
