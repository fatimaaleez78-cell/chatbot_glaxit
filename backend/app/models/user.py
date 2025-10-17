from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base
import enum


class UserRole(enum.Enum):
    ADMIN = "admin"
    SEO_MANAGER = "seo_manager"
    WRITER = "writer"
    VIEWER = "viewer"


class PlanType(enum.Enum):
    STARTER = "starter"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.VIEWER)
    plan_type = Column(Enum(PlanType), default=PlanType.STARTER)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # Usage tracking
    prompts_used_this_month = Column(Integer, default=0)
    content_generated_this_month = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True))
    
    # Relationships
    workspaces = relationship("Workspace", back_populates="owner")
    workspace_members = relationship("WorkspaceMember", back_populates="user")
    prompts = relationship("Prompt", back_populates="created_by")
    contents = relationship("Content", back_populates="created_by")

    def get_prompt_limit(self) -> int:
        """Get prompt limit based on plan type"""
        limits = {
            PlanType.STARTER: 100,
            PlanType.PRO: 1000,
            PlanType.ENTERPRISE: 10000
        }
        return limits.get(self.plan_type, 100)
    
    def get_content_limit(self) -> int:
        """Get content generation limit based on plan type"""
        limits = {
            PlanType.STARTER: 10,
            PlanType.PRO: 100,
            PlanType.ENTERPRISE: 1000
        }
        return limits.get(self.plan_type, 10)
    
    def can_generate_prompt(self) -> bool:
        """Check if user can generate more prompts this month"""
        return self.prompts_used_this_month < self.get_prompt_limit()
    
    def can_generate_content(self) -> bool:
        """Check if user can generate more content this month"""
        return self.content_generated_this_month < self.get_content_limit()