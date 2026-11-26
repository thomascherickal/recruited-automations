"""Chapter 3: a two-step Google ADK pipeline. pip install google-adk
Verified against the ADK docs: SequentialAgent runs sub_agents in order and output_key passes state.
Docs note that graph-based workflows are the newer direction, so check the current ADK docs."""
import os
from google.adk.agents.llm_agent import LlmAgent
from google.adk.agents.sequential_agent import SequentialAgent

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

scout = LlmAgent(name="Scout", model=MODEL, output_key="roles",
                 instruction="List five job role titles that fit the profile the user gives. One per line.")
writer = LlmAgent(name="Writer", model=MODEL, output_key="pitches",
                 instruction="For each role below write a two-line pitch:\n{roles}")

root_agent = SequentialAgent(name="RoleRadar", sub_agents=[scout, writer])
