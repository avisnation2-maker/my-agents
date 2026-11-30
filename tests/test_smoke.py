"""Offline smoke test: the team loads, runs, and answers without a live model."""

import asyncio

import pytest
from mistralai import agents

import main


def test_team_has_ten_specialists() -> None:
    names = [name for name, _, _ in main.TEAM]
    assert len(names) == 10
    assert len(set(names)) == 10
    assert len(main.agent.subagents) == 10


def test_specialists_cannot_start_subagents() -> None:
    for sub in main.agent.subagents:
        assert sub.builtins.subagents is False


def test_agent_has_name_and_model() -> None:
    assert main.agent.name == "multi-agent-team"
    assert main.agent.model == "mistral-large-4"


@pytest.mark.asyncio
async def test_lead_answers_without_specialists() -> None:
    agent = main.agent.override(
        model=agents.testing.ScriptedModel([agents.testing.reply("Hello from the team!")])
    )
    state = await agent.run("hi")
    assert isinstance(state, agents.Completed)
    assert state.text == "Hello from the team!"
