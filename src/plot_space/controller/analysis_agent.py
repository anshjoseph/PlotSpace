"""
implements api endpoint for session management and  agent chat

Endpoints:
    POST /api/v1/session,
    GET  /api/v1/session/{session_id}/active,
    POST /api/v1/session/{session_id}/chat,
    GET /api/v1/session/{session_id}/memory
"""

from fastapi import APIRouter, HTTPException, status, Depends, UploadFile
from plot_space.services.session_service import get_session, Session
from uuid import UUID
from pydantic import BaseModel


_router = APIRouter(
    prefix="/api/v1",
    tags=["Agent"]
)

def get_analysis_agent_router():
    return _router

@_router.post("/sessions")
async def create_session(file:UploadFile, session:Session = Depends(get_session)):
    # TODO: add checks for file type
    file_content = await file.read()
    session_id = session.add_session(file_content.decode())
    
    return {
        "message" : "session is created",
        "status" : "done",
        "session_id" : str(session_id)
    }

@_router.get("/sessions/{session_id}/active")
async def get_sessions(session_id:UUID, session:Session = Depends(get_session)):
    if session.is_present(session_id):
        return {"message" : "session is present"}

    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"session with id: {session_id} is not present"
    )


class ChatMessage(BaseModel):
    message : str

@_router.post("/session/{session_id}/chat")
async def chat_with_session(
        session_id:UUID, 
        message: ChatMessage,
        session:Session = Depends(get_session)
    ):
    agent = session.get_session(session_id)
    result = await agent.chat(message=message.message)
    return {
        "message" : "llm response",
        "status" : "done",
        "result" : result
    }

@_router.get("/session/{session_id}/memory")
async def get_memory(
    session_id:UUID, 
    session:Session = Depends(get_session)
):
    agent = session.get_session(session_id)
    return {
        "message" : "llm memory",
        "status" : "done",
        "memory" : await agent.get_memory()
    }
    

