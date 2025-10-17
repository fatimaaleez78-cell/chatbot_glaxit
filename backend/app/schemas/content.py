from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from ..models.content import ContentType, ContentStatus


class ContentBase(BaseModel):
    title: str
    content_type: ContentType
    content_text: str
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    keywords: Optional[str] = None  # JSON string
    optimization_notes: Optional[str] = None
    schema_markup: Optional[str] = None  # JSON-LD


class ContentCreate(ContentBase):
    workspace_id: int
    prompt_id: Optional[int] = None


class ContentUpdate(BaseModel):
    title: Optional[str] = None
    content_text: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    keywords: Optional[str] = None
    optimization_notes: Optional[str] = None
    schema_markup: Optional[str] = None
    status: Optional[ContentStatus] = None


class ContentInDB(ContentBase):
    id: int
    workspace_id: int
    created_by_id: int
    prompt_id: Optional[int]
    seo_score: float
    readability_score: float
    keyword_density: float
    ai_optimized_for: Optional[str]  # JSON string
    status: ContentStatus
    word_count: int
    impressions: int
    clicks: int
    ai_mentions: int
    created_at: datetime
    updated_at: Optional[datetime]
    published_at: Optional[datetime]

    class Config:
        from_attributes = True


class Content(ContentInDB):
    ctr: Optional[float] = None
    ai_visibility_score: Optional[float] = None

    @classmethod
    def from_orm_with_calculated_fields(cls, obj):
        """Create Content with calculated fields"""
        content = cls.from_orm(obj)
        content.ctr = obj.calculate_ctr()
        content.ai_visibility_score = obj.get_ai_visibility_score()
        return content