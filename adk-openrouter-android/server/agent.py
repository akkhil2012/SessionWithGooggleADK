"""
EdgeChat Agent — Google ADK + OpenRouter (via LiteLLM)

The agent itself. Model routing goes through OpenRouter, so you can swap
models by changing one string (e.g. openrouter/anthropic/claude-sonnet-4,
openrouter/openai/gpt-4o-mini, openrouter/meta-llama/llama-3.1-8b-instruct).
"""

import os

from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm

# LiteLLM reads OPENROUTER_API_KEY from the environment automatically.
# Set it in .env (loaded by main.py) or export it in your shell.
OPENROUTER_MODEL = os.getenv(
    "OPENROUTER_MODEL",
    "openrouter/openai/gpt-4o-mini",
)

root_agent = LlmAgent(
    name="edge_chat_agent",
    model=LiteLlm(model=OPENROUTER_MODEL),
    description="A helpful assistant served to an Android client.",
    instruction=(
        "You are a concise, helpful assistant inside a mobile chat app. "
        "Keep answers short and mobile-friendly. "
        "You have session memory: earlier turns in this session are visible "
        "to you, so use them for context."
    ),
)
