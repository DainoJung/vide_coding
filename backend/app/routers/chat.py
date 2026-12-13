from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict
from ..agent import search_products, get_multiturn_agent
from ..models.chat import ChatRequest, ChatResponse

router = APIRouter()


# 기존 단일 검색 엔드포인트 (하위 호환성)
@router.post("/search", response_model=ChatResponse)
async def search_product(request: ChatRequest):
    """상품 검색 API"""
    try:
        result = search_products(request.message)
        return ChatResponse(
            response=result
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 멀티턴 채팅 관련 모델들
class SessionCreateRequest(BaseModel):
    user_id: Optional[str] = None


class SessionCreateResponse(BaseModel):
    session_id: str
    success: bool = True


class MultiturnChatRequest(BaseModel):
    session_id: str
    message: str


class MultiturnChatResponse(BaseModel):
    session_id: str
    message: str
    success: bool = True


class ConversationHistoryResponse(BaseModel):
    session_id: str
    history: List[Dict]
    success: bool = True


# 멀티턴 채팅 엔드포인트들
@router.post("/session/create", response_model=SessionCreateResponse)
async def create_chat_session(request: SessionCreateRequest):
    """새 채팅 세션 생성"""
    try:
        agent = get_multiturn_agent()
        session_id = agent.create_session(request.user_id)
        
        return SessionCreateResponse(session_id=session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"세션 생성 실패: {str(e)}")


@router.post("/multiturn", response_model=MultiturnChatResponse)
async def multiturn_chat(request: MultiturnChatRequest):
    """멀티턴 채팅"""
    try:
        agent = get_multiturn_agent()
        
        # 세션 존재 확인
        session = agent.get_session(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="세션을 찾을 수 없습니다.")
        
        # 채팅 실행
        response_message = agent.chat(request.session_id, request.message)
        
        return MultiturnChatResponse(
            session_id=request.session_id,
            message=response_message
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"채팅 실패: {str(e)}")


@router.get("/session/{session_id}/history", response_model=ConversationHistoryResponse)
async def get_conversation_history(session_id: str, limit: Optional[int] = None):
    """대화 히스토리 조회"""
    try:
        agent = get_multiturn_agent()
        
        # 세션 존재 확인
        session = agent.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="세션을 찾을 수 없습니다.")
        
        history = agent.get_conversation_history(session_id, limit)
        
        return ConversationHistoryResponse(
            session_id=session_id,
            history=history
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"히스토리 조회 실패: {str(e)}")


@router.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """세션 삭제"""
    try:
        agent = get_multiturn_agent()
        
        success = agent.clear_session(session_id)
        if not success:
            raise HTTPException(status_code=404, detail="세션을 찾을 수 없습니다.")
        
        return {"message": "세션이 성공적으로 삭제되었습니다.", "success": True}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"세션 삭제 실패: {str(e)}")


@router.get("/sessions")
async def list_sessions():
    """활성 세션 목록 조회"""
    try:
        agent = get_multiturn_agent()
        
        sessions_info = []
        for session_id, chat_session in agent.sessions.items():
            sessions_info.append({
                "session_id": session_id,
                "user_id": chat_session.session.user_id,
                "created_at": chat_session.session.created_at.isoformat(),
                "last_activity": chat_session.session.last_activity.isoformat(),
                "message_count": len(chat_session.messages),
                "is_active": chat_session.session.is_active
            })
        
        return {
            "sessions": sessions_info,
            "total_count": len(sessions_info),
            "success": True
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"세션 목록 조회 실패: {str(e)}") 