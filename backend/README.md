# TASK-003: LangGraph Agent 구현 완료

## 개요
LangGraph를 사용한 React Agent 구현이 완료되었습니다. 이 Agent는 DuckDuckGo 검색을 통해 상품 정보를 찾고, Gemini LLM을 사용하여 사용자에게 유용한 정보를 제공합니다.

## 구현된 기능

### 1. LangGraph React Agent
- **create_react_agent** 함수를 사용한 단일 턴 Agent
- **Gemini-2.0-flash** 모델 연동
- **DuckDuckGo Search Tool** 통합
- 한국어 상품 검색 전용 시스템 프롬프트

### 2. FastAPI 통합
- `/chat/` 엔드포인트를 통한 Agent 호출
- 에러 핸들링 및 HTTP 예외 처리
- JSON 요청/응답 처리

### 3. 테스트 커버리지
- Agent 생성 및 실행 테스트
- 상품 검색 함수 테스트
- FastAPI 엔드포인트 테스트
- 에러 상황 테스트

## 설정 방법

### 1. 환경 변수 설정
`.env` 파일을 생성하고 다음 변수들을 설정하세요:

```bash
# AI 모델 API 키 (필수)
GOOGLE_API_KEY=your_google_api_key_here

# LangSmith 모니터링 (선택사항)
LANGSMITH_API_KEY=your_langsmith_api_key_here
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=vibe-coding-w2-1
```

### 2. 의존성 설치
```bash
cd backend
pip install -r requirements.txt
```

### 3. 서버 실행
```bash
python run.py
```

## API 사용법

### 상품 검색
```bash
curl -X POST "http://localhost:8000/chat/" \
  -H "Content-Type: application/json" \
  -d '{"message": "아이폰 15"}'
```

### 응답 예시
```json
{
  "response": "아이폰 15에 대한 상품 정보를 찾았습니다...(검색 결과)"
}
```

## 테스트 실행
```bash
# 모든 테스트 실행
python -m pytest tests/ -v

# Agent 테스트만 실행
python -m pytest tests/test_agent.py -v

# API 테스트만 실행
python -m pytest tests/test_chat.py -v
```

## 기술 스택
- **LangGraph**: React Agent 프레임워크
- **Google Gemini**: LLM 모델
- **DuckDuckGo Search**: 웹 검색 Tool
- **FastAPI**: 웹 API 프레임워크
- **pytest**: 테스트 프레임워크

## 구현 특징
- **단일 턴 처리**: 메모리 없이 각 요청을 독립적으로 처리
- **간단한 구조**: 과도한 모듈화 없이 심플한 아키텍처
- **TDD 개발**: 테스트 우선 개발 방식 적용
- **에러 핸들링**: 안정적인 예외 처리 

# 멀티턴 채팅 API

LangGraph와 Gemini를 활용한 멀티턴 대화형 AI 채팅 시스템

## 주요 기능

- 🧠 **멀티턴 대화**: 이전 대화 맥락을 기억하는 지능형 채팅
- 💾 **메모리 관리**: 사용자별 대화 히스토리 및 컨텍스트 저장
- 🔍 **실시간 검색**: DuckDuckGo를 통한 최신 정보 검색
- 👤 **세션 관리**: UUID 기반 사용자 세션 격리
- 🔄 **상태 관리**: LangGraph의 InMemoryStore 활용
- 🚀 **RESTful API**: FastAPI 기반 현대적 API 설계

## 설치 및 실행

### 1. 환경 설정

```bash
# 의존성 설치
pip install -r requirements.txt

# 환경 변수 설정
cp env.example .env
```

### 2. 환경 변수 설정

`.env` 파일을 열어 다음 값들을 설정하세요:

```env
# 필수: Google API 키
GOOGLE_API_KEY=your_actual_google_api_key_here

# 선택적: 기타 설정들 (기본값 사용 가능)
DEBUG=true
PORT=8000
LLM_MODEL=gemini-2.0-flash
```

### 3. 서버 실행

```bash
# 개발 서버 실행
python run.py

# 또는 직접 uvicorn 실행
uvicorn app.main:app --reload --port 8000
```

서버가 실행되면 다음 주소에서 확인할 수 있습니다:
- API 서버: http://localhost:8000
- API 문서: http://localhost:8000/docs

## API 엔드포인트

### 멀티턴 채팅

- `POST /chat/session/create` - 새 채팅 세션 생성
- `POST /chat/multiturn` - 멀티턴 대화 진행
- `GET /chat/session/{session_id}/history` - 대화 히스토리 조회
- `DELETE /chat/session/{session_id}` - 세션 삭제
- `GET /chat/sessions` - 활성 세션 목록

### 단일 검색 (레거시)

- `POST /chat/search` - 단일 검색 요청

## 사용 예시

### 1. 새 세션 생성

```bash
curl -X POST "http://localhost:8000/chat/session/create" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "user123"}'
```

### 2. 멀티턴 대화

```bash
curl -X POST "http://localhost:8000/chat/multiturn" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session-uuid-here",
    "query": "파이썬에서 비동기 프로그래밍에 대해 설명해줘"
  }'
```

### 3. 대화 히스토리 조회

```bash
curl "http://localhost:8000/chat/session/session-uuid-here/history"
```

## 아키텍처

```
├── app/
│   ├── main.py           # FastAPI 애플리케이션
│   ├── config.py         # 환경 설정 관리
│   ├── agent.py          # MultiturnAgent 및 검색 기능
│   ├── models/           # 데이터 모델
│   │   ├── session.py    # 세션 및 메시지 모델
│   │   └── chat.py       # 채팅 요청/응답 모델
│   └── routers/          # API 라우터
│       └── chat.py       # 채팅 관련 엔드포인트
├── tests/                # 테스트 코드
├── requirements.txt      # Python 의존성
├── env.example          # 환경 변수 예시
└── run.py              # 서버 실행 스크립트
```

## 핵심 기술

- **FastAPI**: 현대적 Python 웹 프레임워크
- **LangGraph**: 상태 관리형 AI 워크플로우
- **Google Gemini**: 대화형 AI 모델
- **InMemoryStore**: 메모리 기반 세션 저장소
- **DuckDuckGo Search**: 실시간 웹 검색
- **Pydantic**: 데이터 검증 및 설정 관리

## 개발

### 테스트 실행

```bash
# 모든 테스트 실행
python -m pytest tests/ -v

# 멀티턴 기능만 테스트
python -m pytest tests/test_multiturn.py -v
```

### 설정 변경

환경 변수 또는 `.env` 파일을 통해 다음 설정들을 조정할 수 있습니다:

- `SESSION_TIMEOUT_MINUTES`: 세션 만료 시간 (기본: 60분)
- `MAX_CONVERSATION_HISTORY`: 최대 대화 히스토리 (기본: 10개)
- `LLM_TEMPERATURE`: AI 모델 창의성 (기본: 0.7)
- `SEARCH_ENABLED`: 검색 기능 활성화 (기본: true)

## 문제 해결

### 일반적인 오류

1. **ModuleNotFoundError**: `pip install -r requirements.txt` 실행
2. **환경 변수 오류**: `.env` 파일에 `GOOGLE_API_KEY` 설정 확인
3. **포트 충돌**: `.env`에서 `PORT` 값 변경

### 로그 확인

디버그 모드에서 자세한 로그를 확인할 수 있습니다:

```env
DEBUG=true
LOG_LEVEL=DEBUG
``` 