"""The chat routes for the multi-agent team, mounted at ``/api/team``."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from api import team_service

router = APIRouter()


class Specialist(BaseModel):
    name: str
    job: str


class RosterResponse(BaseModel):
    lead: str
    specialists: list[Specialist]


class ChatRequest(BaseModel):
    message: Annotated[str, Field(min_length=1, max_length=20_000)]
    session_id: str | None = None


class ChatAccepted(BaseModel):
    session_id: str
    turn_id: str


class TurnStatusResponse(BaseModel):
    turn_id: str
    session_id: str | None = None
    status: str
    reply: str | None = None
    error: str | None = None
    specialists: list[str]


@router.get(
    "",
    operation_id="team_roster",
    summary="The Team Lead and the specialists it can dispatch",
)
async def team_roster() -> RosterResponse:
    return RosterResponse(lead="Team Lead", specialists=team_service.roster())


@router.post(
    "/chat",
    operation_id="team_chat",
    summary="Send a message to the team; poll the returned turn id for the answer",
    responses={503: {"description": "The agent team is not running"}},
)
async def team_chat(request: ChatRequest) -> ChatAccepted:
    if not team_service.team_ready():
        raise HTTPException(status_code=503, detail="The agent team is not ready yet; try again shortly.")
    session_id, turn_id = await team_service.send_message(request.message, request.session_id)
    return ChatAccepted(session_id=session_id, turn_id=turn_id)


@router.get(
    "/chat/{turn_id}",
    operation_id="team_turn_status",
    summary="One turn's status; completed carries the reply, failed the reason",
    responses={404: {"description": "Unknown turn id"}},
)
async def team_turn_status(turn_id: str) -> TurnStatusResponse:
    turn = team_service.turn_status(turn_id)
    if turn is None:
        raise HTTPException(status_code=404, detail="Unknown turn id.")
    return TurnStatusResponse(
        turn_id=turn_id,
        status=turn.status,
        reply=turn.reply,
        error=turn.error,
        specialists=turn.specialists,
    )
