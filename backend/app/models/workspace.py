from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base
from .user import UserRole
import enum


class WorkspaceRole(enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    SEO_MANAGER = "seo_manager"
    WRITER = "writer"
    VIEWER = "viewer"


class Workspace(Base):
    __tablename__ = "workspaces"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    website_url = Column(String)
    industry = Column(String)
    target_keywords = Column(Text)  # JSON string of keywords
    
    # Settings
    is_active = Column(Boolean, default=True)
    
    # Owner
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    owner = relationship("User", back_populates="workspaces")
    members = relationship("WorkspaceMember", back_populates="workspace", cascade="all, delete-orphan")
    prompts = relationship("Prompt", back_populates="workspace")
    contents = relationship("Content", back_populates="workspace")
    analytics = relationship("AnalyticsData", back_populates="workspace")
    integrations = relationship("Integration", back_populates="workspace")


class WorkspaceMember(Base):
    __tablename__ = "workspace_members"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(Enum(WorkspaceRole), default=WorkspaceRole.VIEWER)
    
    # Permissions
    can_create_prompts = Column(Boolean, default=False)
    can_generate_content = Column(Boolean, default=False)
    can_view_analytics = Column(Boolean, default=True)
    can_manage_integrations = Column(Boolean, default=False)
    
    # Timestamps
    joined_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    workspace = relationship("Workspace", back_populates="members")
    user = relationship("User", back_populates="workspace_members")
    
    def has_permission(self, permission: str) -> bool:
        """Check if member has specific permission"""
        permission_map = {
            "create_prompts": self.can_create_prompts,
            "generate_content": self.can_generate_content,
            "view_analytics": self.can_view_analytics,
            "manage_integrations": self.can_manage_integrations,
        }
        
        # Owners and admins have all permissions
        if self.role in [WorkspaceRole.OWNER, WorkspaceRole.ADMIN]:
            return True
            
        return permission_map.get(permission, False)