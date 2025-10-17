from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Enum, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base
import enum


class ContentType(enum.Enum):
    BLOG_POST = "blog_post"
    FAQ = "faq"
    PRODUCT_DESCRIPTION = "product_description"
    META_DESCRIPTION = "meta_description"
    SCHEMA_MARKUP = "schema_markup"
    SOCIAL_MEDIA = "social_media"


class ContentStatus(enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class Content(Base):
    __tablename__ = "contents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    content_type = Column(Enum(ContentType), nullable=False)
    
    # Content data
    content_text = Column(Text, nullable=False)
    meta_title = Column(String)
    meta_description = Column(Text)
    keywords = Column(Text)  # JSON string of target keywords
    
    # SEO optimization data
    seo_score = Column(Float, default=0.0)
    readability_score = Column(Float, default=0.0)
    keyword_density = Column(Float, default=0.0)
    
    # AI optimization
    ai_optimized_for = Column(Text)  # JSON string of AI engines
    optimization_notes = Column(Text)
    
    # Schema markup (if applicable)
    schema_markup = Column(Text)  # JSON-LD schema markup
    
    # Status and metadata
    status = Column(Enum(ContentStatus), default=ContentStatus.DRAFT)
    word_count = Column(Integer, default=0)
    
    # Performance tracking
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    ai_mentions = Column(Integer, default=0)  # Mentions in AI search results
    
    # Relationships
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    prompt_id = Column(Integer, ForeignKey("prompts.id"), nullable=True)  # If generated from prompt
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    published_at = Column(DateTime(timezone=True))
    
    # Relationships
    workspace = relationship("Workspace", back_populates="contents")
    created_by = relationship("User", back_populates="contents")
    prompt = relationship("Prompt")
    
    def calculate_ctr(self) -> float:
        """Calculate click-through rate"""
        if self.impressions == 0:
            return 0.0
        return (self.clicks / self.impressions) * 100
    
    def get_ai_visibility_score(self) -> float:
        """Calculate AI visibility score based on mentions and performance"""
        if self.ai_mentions == 0:
            return 0.0
        
        # Simple scoring algorithm - can be enhanced
        base_score = min(self.ai_mentions * 10, 100)
        seo_bonus = self.seo_score * 0.3
        ctr_bonus = self.calculate_ctr() * 0.2
        
        return min(base_score + seo_bonus + ctr_bonus, 100)