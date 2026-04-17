from fastapi import APIRouter, HTTPException, Request

from app.models.api import ChatTurnRequest, ChatTurnResponse, SessionResponse

router = APIRouter()


@router.post("/chat/turn", response_model=ChatTurnResponse)
async def chat_turn(payload: ChatTurnRequest, request: Request) -> ChatTurnResponse:
    service = request.app.state.container.chat_service
    return await service.process_turn(payload)


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str, request: Request) -> SessionResponse:
    repository = request.app.state.container.repository
    snapshot = await repository.get_session_snapshot(session_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    return SessionResponse(session=snapshot)
