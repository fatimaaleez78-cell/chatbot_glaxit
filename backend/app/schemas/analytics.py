from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime, date


class AnalyticsDataBase(BaseModel):
    date: date
    total_impressions: int = 0
    total_clicks: int = 0
    ai_overview_impressions: int = 0
    perplexity_citations: int = 0
    chatgpt_mentions: int = 0
    visibility_score: float = 0.0
    seo_score: float = 0.0
    content_performance_score: float = 0.0
    competitor_visibility_score: float = 0.0
    market_share_percentage: float = 0.0


class AnalyticsDataCreate(AnalyticsDataBase):
    workspace_id: int


class AnalyticsDataInDB(AnalyticsDataBase):
    id: int
    workspace_id: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class AnalyticsData(AnalyticsDataInDB):
    pass


class VisibilityMetricBase(BaseModel):
    keyword: str
    ai_engine: str
    current_position: Optional[int] = None
    previous_position: Optional[int] = None
    position_change: int = 0
    is_mentioned: int = 0
    mention_context: Optional[str] = None
    mention_sentiment: Optional[str] = None
    click_through_rate: float = 0.0
    impression_share: float = 0.0
    search_query_used: Optional[str] = None
    result_snippet: Optional[str] = None
    measurement_date: date


class VisibilityMetricCreate(VisibilityMetricBase):
    workspace_id: int


class VisibilityMetricInDB(VisibilityMetricBase):
    id: int
    workspace_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class VisibilityMetric(VisibilityMetricInDB):
    pass


class DashboardStats(BaseModel):
    """Dashboard overview statistics"""
    total_prompts: int
    total_content: int
    total_impressions: int
    total_ai_mentions: int
    visibility_score: float
    seo_score: float
    prompts_used_this_month: int
    content_generated_this_month: int
    prompt_limit: int
    content_limit: int


class PerformanceChart(BaseModel):
    """Chart data for performance metrics"""
    labels: List[str]
    datasets: List[Dict]


class AIEnginePerformance(BaseModel):
    """Performance breakdown by AI engine"""
    chatgpt_mentions: int
    perplexity_citations: int
    google_ai_impressions: int
    total_mentions: int