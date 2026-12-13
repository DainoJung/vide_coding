import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """애플리케이션 설정"""
    
    # 앱 기본 설정
    app_name: str = Field(default="Multiturn Chat API", env="APP_NAME")
    app_version: str = Field(default="1.0.0", env="APP_VERSION")
    debug: bool = Field(default=True, env="DEBUG")
    port: int = Field(default=8000, env="PORT")
    
    # API 키
    google_api_key: str = Field(env="GOOGLE_API_KEY")
    
    # 로깅
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # CORS 설정
    cors_origins: List[str] = Field(default=["*"], env="CORS_ORIGINS")
    cors_credentials: bool = Field(default=True, env="CORS_CREDENTIALS")
    cors_methods: List[str] = Field(default=["*"], env="CORS_METHODS")
    cors_headers: List[str] = Field(default=["*"], env="CORS_HEADERS")
    
    # 세션 관리
    session_timeout_minutes: int = Field(default=60, env="SESSION_TIMEOUT_MINUTES")
    max_sessions_per_user: int = Field(default=10, env="MAX_SESSIONS_PER_USER")
    cleanup_interval_minutes: int = Field(default=30, env="CLEANUP_INTERVAL_MINUTES")
    
    # 메모리 저장소
    memory_max_size: int = Field(default=1000, env="MEMORY_MAX_SIZE")
    memory_cleanup_threshold: int = Field(default=800, env="MEMORY_CLEANUP_THRESHOLD")
    
    # LLM Agent 설정
    llm_model: str = Field(default="gemini-2.0-flash", env="LLM_MODEL")
    llm_temperature: float = Field(default=0.7, env="LLM_TEMPERATURE")
    max_conversation_history: int = Field(default=10, env="MAX_CONVERSATION_HISTORY")
    max_memory_search_results: int = Field(default=3, env="MAX_MEMORY_SEARCH_RESULTS")
    
    # 검색 설정
    search_enabled: bool = Field(default=True, env="SEARCH_ENABLED")
    search_timeout_seconds: int = Field(default=10, env="SEARCH_TIMEOUT_SECONDS")
    max_search_results: int = Field(default=5, env="MAX_SEARCH_RESULTS")
    
    # 개발 환경
    reload: bool = Field(default=True, env="RELOAD")
    workers: int = Field(default=1, env="WORKERS")
    
    # 보안 (프로덕션용)
    secret_key: Optional[str] = Field(default=None, env="SECRET_KEY")
    algorithm: str = Field(default="HS256", env="ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # LangSmith (선택사항)
    langchain_tracing_v2: Optional[str] = Field(default=None, env="LANGCHAIN_TRACING_V2")
    langchain_api_key: Optional[str] = Field(default=None, env="LANGCHAIN_API_KEY")
    langchain_project: Optional[str] = Field(default=None, env="LANGCHAIN_PROJECT")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"  # 정의되지 않은 환경 변수 무시


# 전역 설정 인스턴스
settings = Settings()


def get_settings() -> Settings:
    """설정 인스턴스 반환"""
    return settings


# 환경 검증
def validate_environment():
    """필수 환경 변수 검증"""
    if not settings.google_api_key or settings.google_api_key == "your_google_api_key_here":
        raise ValueError(
            "GOOGLE_API_KEY 환경 변수가 설정되지 않았습니다. "
            ".env 파일을 생성하고 실제 Google API 키를 설정해주세요."
        )
    
    print(f"✅ 환경 설정 로드 완료:")
    print(f"   - 앱 이름: {settings.app_name}")
    print(f"   - 버전: {settings.app_version}")
    print(f"   - 디버그 모드: {settings.debug}")
    print(f"   - 포트: {settings.port}")
    print(f"   - LLM 모델: {settings.llm_model}")
    print(f"   - 세션 타임아웃: {settings.session_timeout_minutes}분")
    print(f"   - 검색 활성화: {settings.search_enabled}")


# 앱 시작시 환경 검증 실행
if __name__ == "__main__":
    validate_environment() 