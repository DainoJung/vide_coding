import pytest
import uuid
from unittest.mock import patch, MagicMock, Mock
import os
from datetime import datetime
from app.models.session import SessionModel, ChatSession
from app.models.memory import MemoryItem, MemoryType, UserPreference


class TestSessionModels:
    """세션 모델 테스트"""
    
    def test_session_model_creation(self):
        """세션 모델 생성 테스트"""
        session = SessionModel(user_id="test_user")
        
        assert session.user_id == "test_user"
        assert session.is_active is True
        assert len(session.session_id) > 0
        assert session.created_at is not None
        assert session.last_activity is not None
    
    def test_chat_session_add_message(self):
        """채팅 세션 메시지 추가 테스트"""
        session_model = SessionModel()
        chat_session = ChatSession(session=session_model)
        
        # 메시지 추가
        message = chat_session.add_message("user", "테스트 메시지")
        
        assert message.role == "user"
        assert message.content == "테스트 메시지"
        assert message.session_id == session_model.session_id
        assert len(chat_session.messages) == 1
    
    def test_chat_session_langchain_conversion(self):
        """LangChain 메시지 변환 테스트"""
        session_model = SessionModel()
        chat_session = ChatSession(session=session_model)
        
        # 메시지 추가
        chat_session.add_message("user", "사용자 메시지")
        chat_session.add_message("assistant", "어시스턴트 응답")
        
        # LangChain 메시지로 변환
        langchain_messages = chat_session.to_langchain_messages()
        
        assert len(langchain_messages) == 2
        assert langchain_messages[0].content == "사용자 메시지"
        assert langchain_messages[1].content == "어시스턴트 응답"
    
    def test_conversation_history(self):
        """대화 히스토리 테스트"""
        session_model = SessionModel()
        chat_session = ChatSession(session=session_model)
        
        # 메시지 추가
        chat_session.add_message("user", "첫 번째 메시지")
        chat_session.add_message("assistant", "첫 번째 응답")
        chat_session.add_message("user", "두 번째 메시지")
        chat_session.add_message("assistant", "두 번째 응답")
        
        # 전체 히스토리 조회
        history = chat_session.get_conversation_history()
        assert len(history) == 4
        
        # 제한된 히스토리 조회
        limited_history = chat_session.get_conversation_history(limit=2)
        assert len(limited_history) == 2
        assert limited_history[0]["content"] == "두 번째 메시지"
        assert limited_history[1]["content"] == "두 번째 응답"


class TestMultiturnAgentBasic:
    """멀티턴 에이전트 기본 기능 테스트 (Mock 없이)"""
    
    @patch.dict(os.environ, {'GOOGLE_API_KEY': 'test_key'})
    @patch('app.agent.create_react_agent')
    def test_multiturn_agent_session_management(self, mock_create_agent):
        """세션 관리 기능 테스트"""
        # Mock 설정
        mock_agent = Mock()
        mock_create_agent.return_value = mock_agent
        
        from app.agent import MultiturnAgent
        agent = MultiturnAgent()
        
        # 세션 생성 테스트
        session_id = agent.create_session("test_user")
        assert session_id is not None
        assert len(session_id) > 0
        assert session_id in agent.sessions
        
        # 세션 조회 테스트
        session = agent.get_session(session_id)
        assert session is not None
        assert session.session.user_id == "test_user"
        
        # 존재하지 않는 세션 조회
        non_existent_session = agent.get_session("non_existent")
        assert non_existent_session is None
        
        # 세션 삭제 테스트
        success = agent.clear_session(session_id)
        assert success is True
        assert session_id not in agent.sessions
        
        # 존재하지 않는 세션 삭제 시도
        success = agent.clear_session("non_existent")
        assert success is False
    
    @patch.dict(os.environ, {'GOOGLE_API_KEY': 'test_key'})
    @patch('app.agent.create_react_agent')
    def test_multiturn_agent_basic_chat(self, mock_create_agent):
        """기본 채팅 기능 테스트"""
        # Mock 설정
        mock_agent = Mock()
        mock_agent.invoke.return_value = {
            "messages": [Mock(content="테스트 응답입니다.")]
        }
        mock_create_agent.return_value = mock_agent
        
        from app.agent import MultiturnAgent
        agent = MultiturnAgent()
        
        # 세션 생성
        session_id = agent.create_session()
        
        # 채팅 테스트
        response = agent.chat(session_id, "안녕하세요")
        
        assert response == "테스트 응답입니다."
        
        # 세션에 메시지가 저장되었는지 확인
        session = agent.get_session(session_id)
        assert len(session.messages) == 2  # user + assistant
        assert session.messages[0].role == "user"
        assert session.messages[0].content == "안녕하세요"
        assert session.messages[1].role == "assistant"
        assert session.messages[1].content == "테스트 응답입니다."
    
    @patch.dict(os.environ, {'GOOGLE_API_KEY': 'test_key'})
    @patch('app.agent.create_react_agent')  
    def test_chat_no_session(self, mock_create_agent):
        """존재하지 않는 세션에 채팅 시도 테스트"""
        # Mock 설정
        mock_agent = Mock()
        mock_create_agent.return_value = mock_agent
        
        from app.agent import MultiturnAgent
        agent = MultiturnAgent()
        
        response = agent.chat("non_existent", "안녕하세요")
        assert "세션을 찾을 수 없습니다" in response


class TestMemoryModels:
    """메모리 모델 테스트 (단계 11)"""
    
    def test_user_preference_creation(self):
        """사용자 선호도 모델 테스트"""
        preference = UserPreference(
            preferred_brands=["애플", "삼성"],
            price_range={"min": 100000, "max": 500000},
            price_sensitive=True
        )
        assert len(preference.preferred_brands) == 2
        assert preference.price_range["min"] == 100000
        assert preference.price_sensitive is True
        
    def test_memory_item_creation(self):
        """메모리 아이템 모델 테스트"""
        memory = MemoryItem(
            content="iPhone 15 Pro 찾고 있어요",
            context="상품 검색",
            memory_type=MemoryType.PRODUCT_INTEREST,
            timestamp=datetime.now()
        )
        assert memory.content == "iPhone 15 Pro 찾고 있어요"
        assert memory.memory_type == MemoryType.PRODUCT_INTEREST
        assert memory.importance_score == 1.0


class TestEnhancedMultiturnAgent:
    """향상된 멀티턴 에이전트 테스트 (단계 13-15)"""
    
    @patch.dict(os.environ, {'GOOGLE_API_KEY': 'test_key'})
    @patch('app.agent.create_react_agent')
    def test_memory_operations(self, mock_create_agent):
        """메모리 저장 및 검색 테스트"""
        # Mock 설정
        mock_agent = Mock()
        mock_create_agent.return_value = mock_agent
        
        from app.agent import MultiturnAgent
        agent = MultiturnAgent()
        
        session_id = agent.create_session("test_user")
        
        # 메모리 저장 테스트
        agent.save_memory(
            session_id=session_id,
            content="iPhone 15 Pro 검색했음",
            context="상품 검색",
            preferences={"preferred_brands": ["애플"]}
        )
        
        # 사용자 네임스페이스 테스트
        namespace = agent.get_user_namespace(session_id)
        assert namespace == ("test_user", "memories")
        
        # 메모리 검색 테스트 (Mock 환경에서는 빈 리스트 반환)
        memories = agent.search_memories(session_id, "iPhone", limit=5)
        assert isinstance(memories, list)
        
    @patch.dict(os.environ, {'GOOGLE_API_KEY': 'test_key'})
    @patch('app.agent.create_react_agent')
    def test_preference_extraction(self, mock_create_agent):
        """선호도 추출 테스트"""
        # Mock 설정
        mock_agent = Mock()
        mock_create_agent.return_value = mock_agent
        
        from app.agent import MultiturnAgent
        agent = MultiturnAgent()
        
        # 브랜드 선호도 추출 테스트
        message = "삼성 갤럭시를 좋아해요. 가격이 저렴한 걸 원해요."
        preferences = agent._extract_preferences(message)
        
        assert "preferred_brands" in preferences
        assert "삼성" in preferences["preferred_brands"]
        assert preferences.get("price_sensitive") is True
        
        # 다른 브랜드 테스트
        message2 = "애플 제품을 선호합니다"
        preferences2 = agent._extract_preferences(message2)
        
        assert "preferred_brands" in preferences2
        assert "애플" in preferences2["preferred_brands"]
        
    @patch.dict(os.environ, {'GOOGLE_API_KEY': 'test_key'})
    @patch('app.agent.create_react_agent')
    def test_enhanced_prompt_generation(self, mock_create_agent):
        """향상된 프롬프트 생성 테스트"""
        # Mock 설정
        mock_agent = Mock()
        mock_create_agent.return_value = mock_agent
        
        from app.agent import MultiturnAgent
        agent = MultiturnAgent()
        
        session_id = agent.create_session("test_user")
        session = agent.get_session(session_id)
        
        # 이전 대화 추가
        session.add_message("user", "iPhone 15 가격 알려줘")
        session.add_message("assistant", "iPhone 15 가격은 약 130만원입니다.")
        
        # 향상된 프롬프트 생성
        prompt = agent._get_enhanced_prompt(session_id, "그럼 갤럭시와 비교해줘")
        
        assert "iPhone" in prompt  # 이전 대화 컨텍스트 포함
        assert "상품 최저가 검색" in prompt  # 시스템 프롬프트 포함
        assert "그럼 갤럭시와 비교해줘" in prompt  # 현재 질문 포함
        assert "개인화된 응답" in prompt  # 개인화 기능 포함
        
    @patch.dict(os.environ, {'GOOGLE_API_KEY': 'test_key'})
    @patch('app.agent.create_react_agent')
    def test_performance_monitoring(self, mock_create_agent):
        """성능 모니터링 테스트 (단계 14)"""
        # Mock 설정
        mock_agent = Mock()
        mock_create_agent.return_value = mock_agent
        
        from app.agent import MultiturnAgent
        import time
        
        agent = MultiturnAgent()
        session_id = agent.create_session("test_user")
        
        # 메모리 저장 성능 테스트
        start_time = time.time()
        
        for i in range(10):
            agent.save_memory(
                session_id=session_id,
                content=f"테스트 메모리 {i}",
                context="성능 테스트"
            )
        
        end_time = time.time()
        execution_time = end_time - start_time
        
        # 메모리 저장이 0.1초 이내에 완료되어야 함
        assert execution_time < 0.1


@patch.dict(os.environ, {'GOOGLE_API_KEY': 'test_key'})
@patch('app.agent.create_react_agent')
def test_multiturn_agent_singleton(mock_create_agent):
    """멀티턴 에이전트 싱글톤 테스트"""
    # Mock 설정
    mock_agent = Mock()
    mock_create_agent.return_value = mock_agent
    
    # 전역 인스턴스 초기화
    import app.agent
    app.agent._multiturn_agent = None
    
    from app.agent import get_multiturn_agent
    
    agent1 = get_multiturn_agent()
    agent2 = get_multiturn_agent()
    
    assert agent1 is agent2  # 같은 인스턴스여야 함 