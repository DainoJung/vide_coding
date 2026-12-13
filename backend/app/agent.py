import os
import uuid
from typing import Optional, Dict, List
from datetime import datetime
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import OpenAIEmbeddings
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langgraph.store.base import BaseStore
from langgraph.config import get_store

from .models.session import ChatSession, ChatMessage, SessionModel
from .models.memory import MemoryItem, MemoryType, UserPreference, MemoryNamespace, MemoryFilter
from .config import settings


class MultiturnAgent:
    """멀티턴 대화를 위한 에이전트 클래스"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MultiturnAgent, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized'):
            return
            
        # API 키 초기화
        self._init_api_keys()
        
        # LLM 초기화
        self.llm = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            temperature=settings.llm_temperature
        )
        
        # 도구 설정
        self.search_tool = DuckDuckGoSearchRun()
        self.tools = [self.search_tool] if settings.search_enabled else []
        
        # 메모리 저장소 초기화 (시맨틱 검색 지원)
        self._init_memory_store()
        
        # 체크포인터 초기화 (단기 메모리)
        self.checkpointer = InMemorySaver()
        
        # 세션 저장소 (메모리 기반)
        self.sessions: Dict[str, ChatSession] = {}
        
        # 에이전트 생성
        self.agent = create_react_agent(
            self.llm,
            self.tools,
            checkpointer=self.checkpointer,
            store=self.memory_store
        )
            
        self._initialized = True
        
    def _init_api_keys(self):
        """API 키 초기화"""
        # Google API 키 설정
        google_api_key = self._get_api_key("GOOGLE_API_KEY", settings.google_api_key)
        if google_api_key:
            os.environ["GOOGLE_API_KEY"] = google_api_key
            
    def _get_api_key(self, env_name: str, setting_value: str) -> Optional[str]:
        """다양한 방법으로 API 키 조회"""
        # 1. 설정에서 시도
        if setting_value and setting_value != f"your_{env_name.lower()}_here":
            return setting_value
            
        # 2. 환경 변수에서 시도
        api_key = os.getenv(env_name)
        if api_key:
            return api_key
            
        # 3. .env 파일에서 직접 읽기
        try:
            with open('.env', 'r') as f:
                for line in f:
                    if line.startswith(f'{env_name}='):
                        return line.split('=', 1)[1].strip()
        except:
            pass
        
        return None
        
    def _init_memory_store(self):
        """메모리 저장소 초기화 (단계 1-2 통합)"""
        try:
            # OpenAI 임베딩 초기화 시도
            openai_api_key = self._get_api_key("OPENAI_API_KEY", getattr(settings, 'openai_api_key', ''))
            if openai_api_key:
                os.environ["OPENAI_API_KEY"] = openai_api_key
                embeddings = OpenAIEmbeddings(
                    model="text-embedding-3-small",
                    api_key=openai_api_key
                )
                # 시맨틱 검색 지원 InMemoryStore
                self.memory_store = InMemoryStore(
                    index={
                        "embed": embeddings,
                        "dims": 1536,
                        "fields": ["content", "context", "preferences"]
                    }
                )
                print("✅ 시맨틱 검색 지원 메모리 저장소 초기화 완료")
            else:
                # 기본 InMemoryStore (시맨틱 검색 없음)
                self.memory_store = InMemoryStore()
                print("⚠️ 기본 메모리 저장소 초기화 (OpenAI API 키 없음)")
        except Exception as e:
            # 폴백: 기본 InMemoryStore
            self.memory_store = InMemoryStore()
            print(f"⚠️ 메모리 저장소 초기화 폴백: {e}")
    
    def create_session(self, user_id: Optional[str] = None) -> str:
        """새 세션 생성"""
        session_model = SessionModel(user_id=user_id)
        chat_session = ChatSession(session=session_model)
        
        self.sessions[session_model.session_id] = chat_session
        return session_model.session_id
    
    def get_session(self, session_id: str) -> Optional[ChatSession]:
        """세션 조회"""
        return self.sessions.get(session_id)
    
    def get_user_namespace(self, session_id: str) -> tuple:
        """사용자별 네임스페이스 생성 (단계 3)"""
        session = self.get_session(session_id)
        user_id = session.session.user_id if session else "anonymous"
        return (user_id, "memories")
    
    def search_memories(self, session_id: str, query: str, limit: int = 5) -> List[Dict]:
        """메모리 검색 로직 (단계 5)"""
        namespace = self.get_user_namespace(session_id)
        try:
            memories = self.memory_store.search(namespace, query=query, limit=limit)
            return [
                {
                    "content": m.value.get("content", ""),
                    "context": m.value.get("context", ""),
                    "preferences": m.value.get("preferences", {}),
                    "timestamp": m.value.get("timestamp", ""),
                    "score": getattr(m, 'score', 0.0)
                }
                for m in memories
            ]
        except Exception as e:
            print(f"메모리 검색 오류: {e}")
            return []
    
    def save_memory(self, session_id: str, content: str, context: str = "", preferences: Dict = None):
        """메모리 저장 로직 (단계 5)"""
        namespace = self.get_user_namespace(session_id)
        memory_data = {
            "content": content,
            "context": context,
            "preferences": preferences or {},
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            memory_id = str(uuid.uuid4())
            self.memory_store.put(namespace, memory_id, memory_data)
            print(f"💾 메모리 저장됨: {content[:50]}...")
        except Exception as e:
            print(f"메모리 저장 오류: {e}")
    
    def _extract_preferences(self, message: str) -> Dict:
        """사용자 선호도 추출"""
        preferences = {}
        
        # 간단한 키워드 기반 선호도 추출
        if any(word in message.lower() for word in ["좋아", "선호", "원해", "찾아"]):
            if "가격" in message.lower():
                preferences["price_sensitive"] = True
            if any(brand in message.lower() for brand in ["삼성", "애플", "lg", "소니"]):
                preferences["preferred_brands"] = [word for word in ["삼성", "애플", "lg", "소니"] 
                                                  if word in message.lower()]
        
        return preferences
    
    def _get_enhanced_prompt(self, session_id: str, user_message: str) -> str:
        """메모리를 활용한 향상된 프롬프트 생성 (단계 4-6 통합)"""
        # 관련 메모리 검색
        memories = self.search_memories(session_id, user_message, limit=3)
        
        # 메모리 컨텍스트 구성
        memory_context = ""
        user_preferences = {}
        
        if memories:
            memory_texts = []
            for memory in memories:
                memory_texts.append(f"- {memory['content']}")
                # 선호도 정보 병합
                user_preferences.update(memory['preferences'])
            memory_context = "\n".join(memory_texts)
        
        # 세션 히스토리 가져오기
        session = self.get_session(session_id)
        history_context = ""
        if session and len(session.messages) > 1:
            recent_messages = session.messages[-4:]
            history_context = "\n".join([
                f"{msg.role}: {msg.content}" for msg in recent_messages
            ])
        
        # 개인화된 시스템 프롬프트
        preferences_text = ""
        if user_preferences:
            preferences_text = f"사용자 선호도: {user_preferences}"
        
        enhanced_prompt = f"""
        당신은 상품 최저가 검색 전문 어시스턴트입니다.
        사용자와의 이전 대화 내용과 선호도를 기억하고 개인화된 응답을 제공합니다.
        
        최근 대화 히스토리:
        {history_context}
        
        관련 메모리:
        {memory_context}
        
        {preferences_text}
        
        사용자가 요청한 상품에 대해 판매 사이트가 나오도록 검색어를 수정하고 웹 검색을 통해 상품리스트를 찾아, 
        한국어로 유용하고 정확한 상품 최저가 정보와 구매 링크를 제공해주세요.
        
        검색 결과를 바탕으로:
        1. 상품명과 가격 정보
        2. 구매 가능한 쇼핑몰 또는 사이트 링크
        3. 이전 대화와 사용자 선호도를 참고한 개인화된 추천
        
        위 정보들을 포함하여 친절하고 상세하게 답변해주세요.
        
        현재 사용자 질문: {user_message}
        """
        
        return enhanced_prompt
    
    def chat(self, session_id: str, message: str) -> str:
        """멀티턴 채팅 (단계 7-9 통합)"""
        # 세션 확인
        session = self.get_session(session_id)
        if not session:
            return "세션을 찾을 수 없습니다. 새 세션을 시작해주세요."
        
        try:
            # 사용자 메시지 추가
            session.add_message("user", message)
            
            # 사용자 선호도 추출 및 저장
            preferences = self._extract_preferences(message)
            if preferences or "remember" in message.lower() or len(message) > 15:
                self.save_memory(
                    session_id=session_id,
                    content=message,
                    context="user_query",
                    preferences=preferences
                )
            
            # 향상된 프롬프트 생성
            enhanced_prompt = self._get_enhanced_prompt(session_id, message)
            
            # Agent 설정 (사용자 ID 포함)
            user_id = session.session.user_id
            config = {
                "configurable": {
                    "thread_id": session_id,
                    "user_id": user_id
                }
            }
            
            # Agent 실행
            result = self.agent.invoke({
                "messages": [HumanMessage(content=enhanced_prompt)]
            }, config)
            
            # 응답 추출
            if result and "messages" in result and len(result["messages"]) > 0:
                response_content = result["messages"][-1].content
                
                # 어시스턴트 응답 저장
                session.add_message("assistant", response_content)
                
                # 메모리 저장
                self._save_memory(session_id, message)
                
                return response_content
            else:
                return "응답을 생성할 수 없습니다."
                
        except Exception as e:
            return f"채팅 중 오류가 발생했습니다: {str(e)}"
    
    def get_conversation_history(self, session_id: str, limit: Optional[int] = None) -> List[Dict]:
        """대화 히스토리 조회"""
        session = self.get_session(session_id)
        if not session:
            return []
        
        return session.get_conversation_history(limit)
    
    def clear_session(self, session_id: str) -> bool:
        """세션 삭제"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            return True
        return False


# 전역 agent 인스턴스
_multiturn_agent = None

def get_multiturn_agent() -> MultiturnAgent:
    """멀티턴 에이전트 싱글톤 인스턴스 반환"""
    global _multiturn_agent
    if _multiturn_agent is None:
        _multiturn_agent = MultiturnAgent()
    return _multiturn_agent


# 기존 함수들 유지 (하위 호환성)
def create_agent():
    """LangGraph React Agent를 생성합니다."""
    # Google API 키를 여러 방법으로 시도
    google_api_key = os.getenv("GOOGLE_API_KEY")
    if not google_api_key:
        try:
            with open('.env', 'r') as f:
                for line in f:
                    if line.startswith('GOOGLE_API_KEY='):
                        google_api_key = line.split('=', 1)[1].strip()
                        break
        except:
            pass
    
    # Gemini LLM 모델 초기화
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.0-flash",
        temperature=0.7,
        google_api_key=google_api_key
    )
    
    # DuckDuckGo 검색 Tool 초기화
    search_tool = DuckDuckGoSearchRun()
    tools = [search_tool]
    
    # React Agent 생성 (LangGraph 방식)
    agent = create_react_agent(llm, tools)
    
    return agent


def search_products(query: Optional[str]) -> str:
    """상품 검색 함수"""
    if not query or query.strip() == "":
        return "검색어를 입력해주세요."
    
    try:
        agent = create_agent()
        
        # 시스템 프롬프트를 포함한 메시지 생성
        enhanced_query = f"""
        당신은 상품 최저가 검색 전문 어시스턴트입니다.
        사용자가 요청한 상품에 대해 판매 사이트가 나오도록 검색어를 수정하고 웹 검색을 통해 상품리스트를 찾아, 
        한국어로 유용하고 정확한 상품 최저가 정보와 구매 링크를 제공해주세요.
        
        검색 결과를 바탕으로:
        1. 상품명과 가격 정보
        2. 구매 가능한 쇼핑몰 또는 사이트 링크
        
        위 정보들을 포함하여 친절하고 상세하게 답변해주세요.
        
        사용자 질문: {query}
        """
        
        # Agent 실행
        result = agent.invoke({
            "messages": [HumanMessage(content=enhanced_query)]
        })
        
        # 결과에서 마지막 메시지 내용 추출
        if result and "messages" in result and len(result["messages"]) > 0:
            last_message = result["messages"][-1]
            return last_message.content
        else:
            return "검색 결과를 가져올 수 없습니다."
            
    except Exception as e:
        return f"검색 중 오류가 발생했습니다: {str(e)}" 