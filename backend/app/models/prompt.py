from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Enum, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base
import enum


class PromptStatus(enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"


class AIEngine(enum.Enum):
    CHATGPT = "chatgpt"
    GOOGLE_AI_OVERVIEW = "google_ai_overview"
    PERPLEXITY = "perplexity"
    CLAUDE = "claude"


class Prompt(Base):
    __tablename__ = "prompts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text)
    
    # Core prompt data
    base_prompt = Column(Text, nullable=False)
    keywords = Column(Text)  # JSON string of target keywords
    industry = Column(String)
    target_audience = Column(String)
    
    # AI Engine targeting
    target_engines = Column(Text)  # JSON string of AIEngine enums
    
    # Metadata
    status = Column(Enum(PromptStatus), default=PromptStatus.DRAFT)
    is_template = Column(Boolean, default=False)
    
    # Performance metrics
    total_variants = Column(Integer, default=0)
    best_performance_score = Column(Float, default=0.0)
    
    # Relationships
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    workspace = relationship("Workspace", back_populates="prompts")
    created_by = relationship("User", back_populates="prompts")
    variants = relationship("PromptVariant", back_populates="prompt", cascade="all, delete-orphan")


class PromptVariant(Base):
    __tablename__ = "prompt_variants"

    id = Column(Integer, primary_key=True, index=True)
    prompt_id = Column(Integer, ForeignKey("prompts.id"), nullable=False)
    
    # Variant data
    variant_text = Column(Text, nullable=False)
    optimization_notes = Column(Text)
    
    # Performance tracking
    performance_score = Column(Float, default=0.0)
    test_results = Column(Text)  # JSON string of test results
    
    # AI Engine specific data
    target_engine = Column(Enum(AIEngine), nullable=False)
    engine_specific_params = Column(Text)  # JSON string of engine-specific parameters
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    prompt = relationship("Prompt", back_populates="variants")