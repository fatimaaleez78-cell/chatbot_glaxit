from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from ..models.prompt import PromptStatus, AIEngine


class PromptBase(BaseModel):
    title: str
    description: Optional[str] = None
    base_prompt: str
    keywords: Optional[str] = None  # JSON string
    industry: Optional[str] = None
    target_audience: Optional[str] = None
    target_engines: Optional[str] = None  # JSON string


class PromptCreate(PromptBase):
    workspace_id: int


class PromptUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    base_prompt: Optional[str] = None
    keywords: Optional[str] = None
    industry: Optional[str] = None
    target_audience: Optional[str] = None
    target_engines: Optional[str] = None
    status: Optional[PromptStatus] = None
    is_template: Optional[bool] = None


class PromptInDB(PromptBase):
    id: int
    workspace_id: int
    created_by_id: int
    status: PromptStatus
    is_template: bool
    total_variants: int
    best_performance_score: float
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class Prompt(PromptInDB):
    pass


class PromptVariantBase(BaseModel):
    variant_text: str
    optimization_notes: Optional[str] = None
    target_engine: AIEngine
    engine_specific_params: Optional[str] = None  # JSON string


class PromptVariantCreate(PromptVariantBase):
    prompt_id: int


class PromptVariantUpdate(BaseModel):
    variant_text: Optional[str] = None
    optimization_notes: Optional[str] = None
    performance_score: Optional[float] = None
    test_results: Optional[str] = None
    engine_specific_params: Optional[str] = None
    is_active: Optional[bool] = None


class PromptVariantInDB(PromptVariantBase):
    id: int
    prompt_id: int
    performance_score: float
    test_results: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class PromptVariant(PromptVariantInDB):
    pass