from fastapi import APIRouter
from pydantic import BaseModel

from ..store.tasks import get_session, add_message
from ..services.agent import chat_with_mentor

router = APIRouter()


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    reply: str


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):

    session = get_session(request.session_id)
    if not session:
        return {"error": "Session not found"}, 404

    add_message(request.session_id, "user", request.message)

    reply = await chat_with_mentor(
        query=request.message,
        project_id=session["task_id"],
        analysis=session["analysis"],
        chat_history=session["chat_history"]
    )

    add_message(request.session_id, "assistant", reply)

    return {"reply": reply}


@router.get("/chat/{session_id}/history")
async def get_chat_history(session_id: str):
    session = get_session(session_id)
    if not session:
        return {"error": "Session not found"}, 404

    return {"history": session["chat_history"]}