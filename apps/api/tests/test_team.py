"""The multi-agent team: roster, wiring, and an offline turn with a scripted model."""

import asyncio

import pytest

from api import team_service
from api.team_agents import TEAM, TEAM_NAME, build_agent
from fastapi import FastAPI
from fastapi.testclient import TestClient
from mistralai import agents

from conftest import build_app


@pytest.fixture
def app() -> FastAPI:
    return build_app()


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


def test_team_has_ten_unique_specialists() -> None:
    names = [name for name, _, _ in TEAM]
    assert len(names) == 10
    assert len(set(names)) == 10


def test_agent_wiring() -> None:
    agent = build_agent()
    assert agent.name == TEAM_NAME
    assert len(agent.subagents) == 10
    for sub in agent.subagents:
        assert sub.builtins.subagents is False


def test_roster_lists_the_team(client: TestClient) -> None:
    res = client.get("/api/team")
    assert res.status_code == 200
    data = res.json()
    assert data["lead"] == "Team Lead"
    assert [specialist["name"] for specialist in data["specialists"]] == [name for name, _, _ in TEAM]


def test_chat_refused_while_the_team_is_not_ready(client: TestClient) -> None:
    res = client.post("/api/team/chat", json={"message": "hi"})
    assert res.status_code == 503


def test_turn_status_of_an_unknown_turn(client: TestClient) -> None:
    res = client.get("/api/team/chat/no-such-turn")
    assert res.status_code == 404


def test_scripted_turn_answers_without_a_live_model() -> None:
    async def run() -> object:
        agent = build_agent().override(
            model=agents.testing.ScriptedModel([agents.testing.reply("Hello from the team!")])
        )
        return await agent.run("hi")

    state = asyncio.run(run())
    assert isinstance(state, agents.Completed)
    assert state.text == "Hello from the team!"
