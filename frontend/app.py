import streamlit as st
import requests
import time
import os
import uuid

# 페이지 설정
st.set_page_config(
    page_title="멀티턴 상품 검색 챗봇",
    page_icon="🤖",
    layout="wide"
)

# 상수 설정
BACKEND_URL = "http://localhost:8000/chat"
REQUEST_TIMEOUT = 5 if os.getenv("STREAMLIT_TESTING") else 30

# 세션 상태 초기화
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "use_multiturn" not in st.session_state:
    st.session_state.use_multiturn = True

def create_chat_session() -> str:
    """새 채팅 세션 생성"""
    try:
        response = requests.post(
            f"{BACKEND_URL}/session/create",
            json={"user_id": f"streamlit_user_{str(uuid.uuid4())[:8]}"},
            timeout=REQUEST_TIMEOUT
        )
        if response.status_code == 200:
            return response.json()["session_id"]
        else:
            st.error(f"세션 생성 실패: {response.status_code}")
            return None
    except Exception as e:
        st.error(f"세션 생성 오류: {str(e)}")
        return None

def call_multiturn_api(message: str, session_id: str) -> str:
    """멀티턴 API 호출"""
    try:
        with st.spinner("AI가 이전 대화를 참고하여 답변 중입니다..."):
            response = requests.post(
                f"{BACKEND_URL}/multiturn",
                json={"query": message, "session_id": session_id},
                timeout=REQUEST_TIMEOUT
            )
            
            if response.status_code == 200:
                response_data = response.json()
                return response_data.get("response", "응답을 받을 수 없습니다.")
            else:
                return f"서버 오류가 발생했습니다. (상태 코드: {response.status_code})"
                
    except requests.exceptions.ConnectionError:
        return "백엔드 서버에 연결할 수 없습니다. 서버가 실행 중인지 확인해주세요."
    except requests.exceptions.Timeout:
        return "요청 시간이 초과되었습니다. 다시 시도해주세요."
    except Exception as e:
        return f"요청 중 오류가 발생했습니다: {str(e)}"

def call_single_search_api(message: str) -> str:
    """단일 검색 API 호출 (레거시 지원)"""
    try:
        with st.spinner("AI가 상품을 검색 중입니다..."):
            response = requests.post(
                f"{BACKEND_URL}/search",
                json={"message": message},
                timeout=REQUEST_TIMEOUT
            )
            
            if response.status_code == 200:
                response_data = response.json()
                return response_data.get("response", "응답을 받을 수 없습니다.")
            else:
                return f"서버 오류가 발생했습니다. (상태 코드: {response.status_code})"
                
    except requests.exceptions.ConnectionError:
        return "백엔드 서버에 연결할 수 없습니다. 서버가 실행 중인지 확인해주세요."
    except requests.exceptions.Timeout:
        return "요청 시간이 초과되었습니다. 다시 시도해주세요."
    except Exception as e:
        return f"요청 중 오류가 발생했습니다: {str(e)}"

def display_response_with_stream(response: str):
    """응답을 스트리밍 방식으로 표시"""
    if os.getenv("STREAMLIT_TESTING"):
        st.markdown(response)
        return response
    
    placeholder = st.empty()
    displayed_text = ""
    
    for char in response:
        displayed_text += char
        placeholder.markdown(displayed_text)
        time.sleep(0.02)
    
    return response

# 메인 앱 UI
st.title("🤖 멀티턴 상품 검색 챗봇")

# 사이드바에서 채팅 모드 선택
with st.sidebar:
    st.header("⚙️ 설정")
    
    use_multiturn = st.radio(
        "채팅 모드 선택:",
        ["멀티턴 대화", "단일 검색"],
        index=0 if st.session_state.use_multiturn else 1,
        help="멀티턴: 이전 대화 기억, 단일: 매번 새로운 질문"
    )
    
    # 모드 변경 감지
    if (use_multiturn == "멀티턴 대화") != st.session_state.use_multiturn:
        st.session_state.use_multiturn = (use_multiturn == "멀티턴 대화")
        if st.session_state.use_multiturn:
            st.session_state.session_id = None  # 새 세션 필요
        st.rerun()
    
    # 멀티턴 모드에서 세션 정보 표시
    if st.session_state.use_multiturn:
        if st.session_state.session_id:
            st.success(f"세션 ID: {st.session_state.session_id[:8]}...")
        else:
            st.info("새 세션이 필요합니다")
    
    st.divider()
    
    st.header("💡 사용법")
    if st.session_state.use_multiturn:
        st.markdown("""
        **멀티턴 대화 모드:**
        - 이전 대화를 기억합니다
        - 연속적인 질문이 가능합니다
        - "그 제품 가격은?" 같은 참조 질문 가능
        
        **예시:**
        1. "iPhone 15 알려줘"
        2. "그 제품 가격은?"
        3. "다른 색상도 있어?"
        """)
    else:
        st.markdown("""
        **단일 검색 모드:**
        - 매번 독립적인 검색
        - 이전 대화 기억 안함
        - 빠른 일회성 검색에 적합
        
        **예시:**
        - "iPhone 15 Pro 가격"
        - "노트북 추천"
        - "무선 이어폰 비교"
        """)
    
    if st.button("채팅 기록 삭제"):
        st.session_state.messages = []
        if st.session_state.use_multiturn:
            st.session_state.session_id = None
        st.rerun()

# 멀티턴 모드에서 세션 생성
if st.session_state.use_multiturn and not st.session_state.session_id:
    with st.spinner("새 채팅 세션을 생성 중입니다..."):
        session_id = create_chat_session()
        if session_id:
            st.session_state.session_id = session_id
            st.success("새 채팅 세션이 생성되었습니다!")
            time.sleep(1)
            st.rerun()
        else:
            st.error("채팅 세션 생성에 실패했습니다. 단일 검색 모드를 사용해주세요.")

# 모드별 안내 메시지
if st.session_state.use_multiturn:
    st.markdown("💬 **멀티턴 대화 모드**: 이전 대화를 기억하며 연속적인 질문이 가능합니다.")
else:
    st.markdown("🔍 **단일 검색 모드**: 매번 독립적인 검색을 수행합니다.")

# 채팅 히스토리 표시
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 사용자 입력 처리
if prompt := st.chat_input("상품에 대해 질문해주세요!"):
    if not prompt.strip():
        st.warning("메시지를 입력해주세요.")
    else:
        # 사용자 메시지 추가 및 표시
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # API 호출 (모드에 따라)
        with st.chat_message("assistant"):
            if st.session_state.use_multiturn and st.session_state.session_id:
                response = call_multiturn_api(prompt, st.session_state.session_id)
            else:
                response = call_single_search_api(prompt)
            
            final_response = display_response_with_stream(response)
            
        # 어시스턴트 응답을 세션 상태에 저장
        st.session_state.messages.append({"role": "assistant", "content": final_response}) 