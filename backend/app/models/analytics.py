from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Float, Date
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base


class AnalyticsData(Base):
    __tablename__ = "analytics_data"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    
    # Date for the analytics data
    date = Column(Date, nullable=False)
    
    # Overall metrics
    total_impressions = Column(Integer, default=0)
    total_clicks = Column(Integer, default=0)
    ai_overview_impressions = Column(Integer, default=0)
    perplexity_citations = Column(Integer, default=0)
    chatgpt_mentions = Column(Integer, default=0)
    
    # Performance scores
    visibility_score = Column(Float, default=0.0)
    seo_score = Column(Float, default=0.0)
    content_performance_score = Column(Float, default=0.0)
    
    # Competitor data
    competitor_visibility_score = Column(Float, default=0.0)
    market_share_percentage = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    workspace = relationship("Workspace", back_populates="analytics")


class VisibilityMetric(Base):
    __tablename__ = "visibility_metrics"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    
    # Metric identification
    keyword = Column(String, nullable=False)
    ai_engine = Column(String, nullable=False)  # chatgpt, google_ai_overview, perplexity
    
    # Position tracking
    current_position = Column(Integer)  # Position in AI results (1-10, null if not found)
    previous_position = Column(Integer)
    position_change = Column(Integer, default=0)
    
    # Mention tracking
    is_mentioned = Column(Integer, default=0)  # 1 if mentioned, 0 if not
    mention_context = Column(Text)  # Context where brand/content was mentioned
    mention_sentiment = Column(String)  # positive, neutral, negative
    
    # Performance data
    click_through_rate = Column(Float, default=0.0)
    impression_share = Column(Float, default=0.0)
    
    # Metadata
    search_query_used = Column(Text)  # The actual query used to test
    result_snippet = Column(Text)  # The AI response snippet
    
    # Date tracking
    measurement_date = Column(Date, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    workspace = relationship("Workspace")


class CompetitorAnalysis(Base):
    __tablename__ = "competitor_analysis"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    
    # Competitor info
    competitor_domain = Column(String, nullable=False)
    competitor_name = Column(String)
    
    # Analysis data
    ai_visibility_score = Column(Float, default=0.0)
    total_ai_mentions = Column(Integer, default=0)
    chatgpt_mentions = Column(Integer, default=0)
    perplexity_citations = Column(Integer, default=0)
    google_ai_mentions = Column(Integer, default=0)
    
    # Content analysis
    content_quality_score = Column(Float, default=0.0)
    seo_optimization_score = Column(Float, default=0.0)
    
    # Keywords they rank for
    top_keywords = Column(Text)  # JSON string of keywords
    
    # Analysis date
    analysis_date = Column(Date, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    workspace = relationship("Workspace")