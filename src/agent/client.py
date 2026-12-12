"""Thin Anthropic API client wrapper. Isolated here so src/agent/triage.py
stays testable with a mocked call_agent — no live API key needed for
pytest. See docs/system_specification.md section 8."""

import os

import anthropic

from src.utils.config import load_config


class AgentConfigError(RuntimeError):
    """Raised when the agent can't run due to missing configuration
    (e.g. no ANTHROPIC_API_KEY) — distinct from a bad LLM response."""


def get_client() -> anthropic.Anthropic:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise AgentConfigError(
            "ANTHROPIC_API_KEY is not set. Export it in your shell before "
            "starting the API — see README.md for setup."
        )
    return anthropic.Anthropic(api_key=api_key)


def call_agent(system_prompt: str, user_prompt: str) -> str:
    cfg = load_config()["agent"]
    client = get_client()

    response = client.messages.create(
        model=cfg["model"],
        max_tokens=cfg["max_tokens"],
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return response.content[0].text
