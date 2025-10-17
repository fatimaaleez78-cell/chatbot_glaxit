from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base
import enum


class IntegrationType(enum.Enum):
    GOOGLE_SEARCH_CONSOLE = "google_search_console"
    WORDPRESS = "wordpress"
    HUBSPOT = "hubspot"
    SEMRUSH = "semrush"
    AHREFS = "ahrefs"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class IntegrationStatus(enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    PENDING = "pending"


class Integration(Base):
    __tablename__ = "integrations"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    
    # Integration details
    integration_type = Column(Enum(IntegrationType), nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text)
    
    # Configuration
    config_data = Column(Text)  # JSON string of configuration parameters
    credentials = Column(Text)  # Encrypted credentials/tokens
    
    # Status
    status = Column(Enum(IntegrationStatus), default=IntegrationStatus.PENDING)
    last_sync_at = Column(DateTime(timezone=True))
    last_error = Column(Text)
    
    # Usage tracking
    api_calls_this_month = Column(Integer, default=0)
    data_synced_count = Column(Integer, default=0)
    
    # Settings
    auto_sync_enabled = Column(Boolean, default=True)
    sync_frequency_hours = Column(Integer, default=24)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    workspace = relationship("Workspace", back_populates="integrations")
    
    def is_healthy(self) -> bool:
        """Check if integration is healthy and working"""
        return self.status == IntegrationStatus.ACTIVE and self.last_error is None
    
    def needs_sync(self) -> bool:
        """Check if integration needs to sync data"""
        if not self.auto_sync_enabled:
            return False
            
        if self.last_sync_at is None:
            return True
            
        from datetime import datetime, timedelta
        next_sync = self.last_sync_at + timedelta(hours=self.sync_frequency_hours)
        return datetime.utcnow() >= next_sync


class APIUsage(Base):
    __tablename__ = "api_usage"

    id = Column(Integer, primary_key=True, index=True)
    integration_id = Column(Integer, ForeignKey("integrations.id"), nullable=False)
    
    # Usage details
    endpoint = Column(String, nullable=False)
    method = Column(String, nullable=False)
    response_code = Column(Integer)
    response_time_ms = Column(Integer)
    
    # Cost tracking
    cost_credits = Column(Integer, default=0)  # Internal credit system
    
    # Request/response data (for debugging)
    request_data = Column(Text)  # JSON string of request
    response_data = Column(Text)  # JSON string of response (truncated)
    error_message = Column(Text)
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    integration = relationship("Integration")