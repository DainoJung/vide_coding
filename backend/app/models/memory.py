from pydantic import BaseModel
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum


class MemoryType(str, Enum):
    """메모리 타입"""
    USER_PREFERENCE = "user_preference"
    SEARCH_HISTORY = "search_history"
    PRODUCT_INTEREST = "product_interest"
    CONVERSATION = "conversation"


class UserPreference(BaseModel):
    """사용자 선호도 모델"""
    preferred_brands: List[str] = []
    price_range: Optional[Dict[str, float]] = None  # {"min": 100000, "max": 500000}
    categories: List[str] = []
    price_sensitive: bool = False
    quality_focused: bool = False


class MemoryItem(BaseModel):
    """메모리 아이템 모델"""
    content: str
    context: str = ""
    memory_type: MemoryType = MemoryType.CONVERSATION
    preferences: UserPreference = UserPreference()
    timestamp: datetime
    metadata: Dict[str, Any] = {}
    importance_score: float = 1.0  # 0.0 ~ 1.0
    
    
class SearchResult(BaseModel):
    """메모리 검색 결과"""
    memory: MemoryItem
    relevance_score: float
    similarity_score: float = 0.0


class MemoryNamespace(BaseModel):
    """메모리 네임스페이스"""
    user_id: str
    context: str = "memories"
    
    def to_tuple(self) -> tuple:
        return (self.user_id, self.context)


class MemoryFilter(BaseModel):
    """메모리 필터"""
    memory_types: Optional[List[MemoryType]] = None
    min_importance: float = 0.0
    time_range: Optional[Dict[str, datetime]] = None  # {"start": datetime, "end": datetime}
    has_preferences: Optional[bool] = None 