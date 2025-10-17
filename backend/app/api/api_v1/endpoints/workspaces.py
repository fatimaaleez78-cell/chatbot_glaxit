from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ....core.database import get_db
from ....core.deps import get_current_user, get_workspace_member, require_workspace_permission
from ....models.user import User
from ....models.workspace import Workspace, WorkspaceMember
from ....schemas.workspace import (
    Workspace as WorkspaceSchema, 
    WorkspaceCreate, 
    WorkspaceUpdate,
    WorkspaceMember as WorkspaceMemberSchema,
    WorkspaceMemberCreate
)

router = APIRouter()


@router.post("/", response_model=WorkspaceSchema)
def create_workspace(
    *,
    db: Session = Depends(get_db),
    workspace_in: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Create new workspace"""
    workspace = Workspace(
        **workspace_in.dict(),
        owner_id=current_user.id
    )
    db.add(workspace)
    db.commit()
    db.refresh(workspace)
    return workspace


@router.get("/", response_model=List[WorkspaceSchema])
def read_workspaces(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Retrieve workspaces for current user"""
    # Get workspaces where user is owner
    owned_workspaces = db.query(Workspace).filter(
        Workspace.owner_id == current_user.id
    ).offset(skip).limit(limit).all()
    
    # Get workspaces where user is a member
    member_workspaces = db.query(Workspace).join(WorkspaceMember).filter(
        WorkspaceMember.user_id == current_user.id
    ).offset(skip).limit(limit).all()
    
    # Combine and deduplicate
    all_workspaces = {ws.id: ws for ws in owned_workspaces + member_workspaces}
    return list(all_workspaces.values())


@router.get("/{workspace_id}", response_model=WorkspaceSchema)
def read_workspace(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    member: WorkspaceMember = Depends(get_workspace_member),
) -> Any:
    """Get workspace by ID"""
    workspace = db.query(Workspace).filter(Workspace.id == workspace_id).first()
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace


@router.put("/{workspace_id}", response_model=WorkspaceSchema)
def update_workspace(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    workspace_in: WorkspaceUpdate,
    member: WorkspaceMember = Depends(require_workspace_permission("manage_workspace")),
) -> Any:
    """Update workspace"""
    workspace = db.query(Workspace).filter(Workspace.id == workspace_id).first()
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    update_data = workspace_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(workspace, field, value)
    
    db.commit()
    db.refresh(workspace)
    return workspace


@router.post("/{workspace_id}/members", response_model=WorkspaceMemberSchema)
def add_workspace_member(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    member_in: WorkspaceMemberCreate,
    current_member: WorkspaceMember = Depends(require_workspace_permission("manage_members")),
) -> Any:
    """Add member to workspace"""
    # Check if user exists
    user = db.query(User).filter(User.id == member_in.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if already a member
    existing_member = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == member_in.user_id
    ).first()
    if existing_member:
        raise HTTPException(status_code=400, detail="User is already a member")
    
    member = WorkspaceMember(
        workspace_id=workspace_id,
        **member_in.dict()
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


@router.get("/{workspace_id}/members", response_model=List[WorkspaceMemberSchema])
def read_workspace_members(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    member: WorkspaceMember = Depends(get_workspace_member),
) -> Any:
    """Get workspace members"""
    members = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == workspace_id
    ).all()
    return members


@router.delete("/{workspace_id}/members/{member_id}")
def remove_workspace_member(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    member_id: int,
    current_member: WorkspaceMember = Depends(require_workspace_permission("manage_members")),
) -> Any:
    """Remove member from workspace"""
    member = db.query(WorkspaceMember).filter(
        WorkspaceMember.id == member_id,
        WorkspaceMember.workspace_id == workspace_id
    ).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    db.delete(member)
    db.commit()
    return {"message": "Member removed successfully"}