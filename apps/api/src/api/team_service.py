"""Runs the multi-agent team in-process and tracks each chat turn.

The Team Lead and its ten specialists are Agents SDK sessions on this process's
event loop: model calls go to the Mistral API, sessions stay in memory, so they
end when the API restarts. A turn runs in a background task; the chat page
polls its status by turn id.
"""

import asyncio
import os
from dataclasses import dataclass, field
from uuid import uuid4

from env.mistral import env as mistral_env
from mistralai import agents
from utils.mistral import mistral_app_token, mistral_credential_configured

from api.team_agents import TEAM, build_agent

# The type of a session handle: an id plus a client, nothing to close per request.
Session = object


def ensure_credentials() -> None:
    """Give the Agents SDK the credential `utils.mistral` manages, when it has no key of its own.

    On the deployed API the platform mounts a service-account token at
    MISTRAL_SA_TOKEN_PATH and reserves MISTRAL_API_KEY, so the SDK's key is taken
    from the token file, re-read per turn to survive a rotation. A real
    MISTRAL_API_KEY, as in local development, always wins and is left alone.
    """
    if not os.environ.get("MISTRAL_API_KEY", "").strip() and mistral_credential_configured():
        os.environ["MISTRAL_API_KEY"] = mistral_app_token()
    if mistral_env.mistral_base_url and not os.environ.get("MISTRAL_API_URL", "").strip():
        os.environ["MISTRAL_API_URL"] = mistral_env.mistral_base_url


@dataclass
class Turn:
    """One chat turn's status, polled by the page until it leaves ``running``."""

    status: str = "running"
    reply: str | None = None
    error: str | None = None
    specialists: list[str] = field(default_factory=list)


_agent: agents.Agent | None = None
_runtime = None
_sessions: dict[str, object] = {}
_turns: dict[str, Turn] = {}
_tasks: dict[str, asyncio.Task] = {}


async def open_runtime() -> None:
    """Bind the team to this event loop's local runtime; sessions live until close_runtime."""
    global _agent, _runtime
    if _runtime is None:
        _agent = build_agent()
        _runtime = agents.local_runtime()


async def close_runtime() -> None:
    """End every session and free the runtime; in-flight turns are cancelled with it."""
    global _agent, _runtime
    for task in _tasks.values():
        task.cancel()
    _tasks.clear()
    _sessions.clear()
    _turns.clear()
    _agent = None
    if _runtime is not None:
        runtime, _runtime = _runtime, None
        await runtime.__aexit__(None, None, None)


def roster() -> list[dict[str, str]]:
    """The team the page shows: every specialist's name and job."""
    return [{"name": name, "job": job} for name, job, _ in TEAM]


def team_ready() -> bool:
    return _agent is not None


def _specialists_of(session: object) -> list[str]:
    subs = getattr(session, "subagents", None)
    if subs is None:
        return []
    return [name for name in (getattr(sub, "name", None) for sub in subs) if name]


async def _run_turn(turn_id: str, session: object, message: str) -> None:
    turn = _turns[turn_id]
    try:
        ensure_credentials()
        state = await session.run(message)  # type: ignore[attr-defined]
        if isinstance(state, agents.Busy):
            turn.status = "failed"
            turn.error = "The team is still working on the previous message."
            return
        turn.reply = state.text
        if isinstance(state, agents.Failed):
            turn.status = "failed"
            turn.error = state.text or "The turn failed."
        elif isinstance(state, agents.Completed):
            turn.status = "completed"
        else:
            turn.status = "completed"
            turn.error = f"The turn ended with an unusual status: {type(state).__name__}."
        turn.specialists = _specialists_of(session)
    except asyncio.CancelledError:
        raise
    except Exception as error:  # noqa: BLE001 - a failed turn is data for the page, not a crash
        turn.status = "failed"
        turn.error = str(error)
    finally:
        _tasks.pop(turn_id, None)


async def send_message(message: str, session_id: str | None) -> tuple[str, str]:
    """Send one message to the team; returns (session_id, turn_id) to poll.

    A session id the API does not know (it restarted, for instance) starts a
    fresh session rather than failing: the conversation simply begins again.
    """
    if _agent is None:
        raise RuntimeError("The agent team is not running")
    session = _sessions.get(session_id) if session_id else None
    if session is None:
        session = await _agent.start_session()
        _sessions[session.session_id] = session
    turn_id = str(uuid4())
    _turns[turn_id] = Turn()
    _tasks[turn_id] = asyncio.create_task(_run_turn(turn_id, session, message))
    return session.session_id, turn_id


def turn_status(turn_id: str) -> Turn | None:
    return _turns.get(turn_id)
