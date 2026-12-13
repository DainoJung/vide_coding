#!/usr/bin/env python3
"""
멀티턴 채팅 API 서버 실행 스크립트
"""

import uvicorn
from app.config import settings, validate_environment


def main():
    """서버 실행"""
    try:
        # 환경 변수 검증
        validate_environment()
        
        print(f"\n🚀 {settings.app_name} v{settings.app_version} 시작 중...")
        print(f"📡 서버 주소: http://localhost:{settings.port}")
        print(f"📚 API 문서: http://localhost:{settings.port}/docs")
        print(f"🔄 개발 모드: {'ON' if settings.debug else 'OFF'}")
        
        # 서버 실행
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=settings.port,
            reload=settings.reload and settings.debug,
            workers=settings.workers,
            log_level=settings.log_level.lower()
        )
        
    except ValueError as e:
        print(f"❌ 환경 설정 오류: {e}")
        print("\n💡 해결 방법:")
        print("   1. backend 디렉토리에서 다음 명령어를 실행하세요:")
        print("      cp env.example .env")
        print("   2. .env 파일을 열어 GOOGLE_API_KEY를 실제 값으로 설정하세요.")
        return
        
    except Exception as e:
        print(f"❌ 서버 시작 오류: {e}")


if __name__ == "__main__":
    main() 