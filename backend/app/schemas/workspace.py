from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class WorkspaceBase(BaseModel):
    name: str
    description: Optional[str] = None
    website_url: Optional[str] = None
    industry: Optional[str] = None
    target_keywords: Optional[str] = None  # JSON string


class WorkspaceCreate(WorkspaceBase):
    pass


class WorkspaceUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    website_url: Optional[str] = None
    industry: Optional[str] = None
    target_keywords: Optional[str] = None
    is_active: Optional[bool] = None


class WorkspaceInDB(WorkspaceBase):
    id: int
    owner_id: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class Workspace(WorkspaceInDB):
    pass


class WorkspaceMemberBase(BaseModel):
    user_id: int
    role: str
    can_create_prompts: bool = False
    can_generate_content: bool = False
    can_view_analytics: bool = True
    can_manage_integrations: bool = False


class WorkspaceMemberCreate(WorkspaceMemberBase):
    pass


class WorkspaceMember(WorkspaceMemberBase):
    id: int
    workspace_id: int
    joined_at: datetime

    class Config:
        from_attributes = True