import uuid
from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from langchain_core.messages import BaseMessage


class SessionModel(BaseModel):
    """사용자 세션 모델"""
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    last_activity: datetime = Field(default_factory=datetime.now)
    is_active: bool = True
    metadata: Dict = Field(default_factory=dict)


class ChatMessage(BaseModel):
    """채팅 메시지 모델"""
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    session_id: str
    metadata: Dict = Field(default_factory=dict)


class ChatSession(BaseModel):
    """채팅 세션 모델"""
    session: SessionModel
    messages: List[ChatMessage] = Field(default_factory=list)
    memory_context: Dict = Field(default_factory=dict)
    
    def add_message(self, role: str, content: str, metadata: Dict = None) -> ChatMessage:
        """메시지 추가"""
        message = ChatMessage(
            role=role,
            content=content,
            session_id=self.session.session_id,
            metadata=metadata or {}
        )
        self.messages.append(message)
        self.session.last_activity = datetime.now()
        return message
    
    def get_conversation_history(self, limit: Optional[int] = None) -> List[Dict]:
        """대화 히스토리 반환"""
        messages = self.messages[-limit:] if limit else self.messages
        return [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]
    
    def to_langchain_messages(self, limit: Optional[int] = None) -> List[BaseMessage]:
        """LangChain 메시지 형식으로 변환"""
        from langchain_core.messages import HumanMessage, AIMessage
        
        messages = self.messages[-limit:] if limit else self.messages
        langchain_messages = []
        
        for msg in messages:
            if msg.role == "user":
                langchain_messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                langchain_messages.append(AIMessage(content=msg.content))
        
        return langchain_messages 