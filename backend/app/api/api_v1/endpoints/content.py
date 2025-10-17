import json
from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from ....core.database import get_db
from ....core.deps import get_current_user, get_workspace_member, require_workspace_permission
from ....models.user import User
from ....models.content import Content, ContentType
from ....models.workspace import WorkspaceMember
from ....schemas.content import (
    Content as ContentSchema,
    ContentCreate,
    ContentUpdate
)
from ....services.content_generator import ContentGenerator

router = APIRouter()
content_generator = ContentGenerator()


@router.post("/", response_model=ContentSchema)
def create_content(
    *,
    db: Session = Depends(get_db),
    content_in: ContentCreate,
    current_user: User = Depends(get_current_user),
    member: WorkspaceMember = Depends(require_workspace_permission("generate_content")),
) -> Any:
    """Create new content"""
    # Check usage limits
    if not current_user.can_generate_content():
        raise HTTPException(
            status_code=429,
            detail=f"Monthly content limit reached ({current_user.get_content_limit()})"
        )
    
    content = Content(
        **content_in.dict(exclude={"workspace_id"}),
        workspace_id=content_in.workspace_id,
        created_by_id=current_user.id
    )
    
    # Calculate word count
    content.word_count = len(content.content_text.split())
    
    db.add(content)
    
    # Update user usage
    current_user.content_generated_this_month += 1
    
    db.commit()
    db.refresh(content)
    return content


@router.get("/workspace/{workspace_id}", response_model=List[ContentSchema])
def read_workspace_content(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    skip: int = 0,
    limit: int = 100,
    content_type: ContentType = None,
    member: WorkspaceMember = Depends(get_workspace_member),
) -> Any:
    """Get content for workspace"""
    query = db.query(Content).filter(Content.workspace_id == workspace_id)
    
    if content_type:
        query = query.filter(Content.content_type == content_type)
    
    contents = query.offset(skip).limit(limit).all()
    return contents


@router.get("/{content_id}", response_model=ContentSchema)
def read_content(
    *,
    db: Session = Depends(get_db),
    content_id: int,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get content by ID"""
    content = db.query(Content).filter(Content.id == content_id).first()
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Check access through workspace membership
    member = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == content.workspace_id,
        WorkspaceMember.user_id == current_user.id
    ).first()
    
    if not member and content.workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return content


@router.put("/{content_id}", response_model=ContentSchema)
def update_content(
    *,
    db: Session = Depends(get_db),
    content_id: int,
    content_in: ContentUpdate,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Update content"""
    content = db.query(Content).filter(Content.id == content_id).first()
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Check if user can edit
    if content.created_by_id != current_user.id:
        member = db.query(WorkspaceMember).filter(
            WorkspaceMember.workspace_id == content.workspace_id,
            WorkspaceMember.user_id == current_user.id
        ).first()
        if not member or not member.has_permission("generate_content"):
            raise HTTPException(status_code=403, detail="Permission denied")
    
    update_data = content_in.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(content, field, value)
    
    # Recalculate word count if content changed
    if "content_text" in update_data:
        content.word_count = len(content.content_text.split())
    
    db.commit()
    db.refresh(content)
    return content


@router.post("/generate")
async def generate_content(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    content_type: ContentType,
    topic: str,
    keywords: List[str],
    target_audience: str = None,
    industry: str = None,
    word_count: int = None,
    ai_engines: List[str] = None,
    current_user: User = Depends(get_current_user),
    member: WorkspaceMember = Depends(require_workspace_permission("generate_content")),
) -> Any:
    """Generate AI-optimized content"""
    # Check usage limits
    if not current_user.can_generate_content():
        raise HTTPException(
            status_code=429,
            detail=f"Monthly content limit reached ({current_user.get_content_limit()})"
        )
    
    try:
        # Generate content using AI
        generated_data = await content_generator.generate_seo_content(
            content_type=content_type,
            topic=topic,
            keywords=keywords,
            target_audience=target_audience,
            industry=industry,
            word_count=word_count,
            ai_engines=ai_engines
        )
        
        # Create content record
        content = Content(
            title=generated_data.get("title", topic),
            content_type=content_type,
            content_text=generated_data.get("content", ""),
            meta_title=generated_data.get("meta_title"),
            meta_description=generated_data.get("meta_description"),
            keywords=json.dumps(keywords),
            seo_score=generated_data.get("seo_score", 0.0),
            readability_score=generated_data.get("readability_score", 0.0),
            keyword_density=generated_data.get("keyword_density", 0.0),
            word_count=generated_data.get("word_count", 0),
            schema_markup=generated_data.get("schema_markup"),
            ai_optimized_for=json.dumps(ai_engines) if ai_engines else None,
            optimization_notes="AI-generated content",
            workspace_id=workspace_id,
            created_by_id=current_user.id
        )
        
        db.add(content)
        
        # Update user usage
        current_user.content_generated_this_month += 1
        
        db.commit()
        db.refresh(content)
        
        return {
            "content": content,
            "generation_details": {
                "seo_analysis": generated_data.get("keyword_analysis", {}),
                "optimization_notes": generated_data.get("optimization_notes", ""),
                "ai_engines_optimized": ai_engines or []
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Content generation failed: {str(e)}")


@router.post("/{content_id}/analyze-seo")
async def analyze_content_seo(
    *,
    db: Session = Depends(get_db),
    content_id: int,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Analyze content for SEO performance"""
    content = db.query(Content).filter(Content.id == content_id).first()
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Check access
    member = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == content.workspace_id,
        WorkspaceMember.user_id == current_user.id
    ).first()
    
    if not member and content.workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        # Get keywords for analysis
        keywords = json.loads(content.keywords) if content.keywords else []
        
        # Analyze content using the content generator's analysis methods
        analysis = content_generator._analyze_seo_content(content.content_text, keywords)
        
        # Update content with new analysis
        content.seo_score = analysis["seo_score"]
        content.readability_score = analysis["readability_score"]
        content.keyword_density = analysis["keyword_density"]
        
        db.commit()
        
        return {
            "content_id": content_id,
            "seo_analysis": analysis,
            "recommendations": [
                "Optimize keyword density if below 1% or above 3%",
                "Improve readability score by using shorter sentences",
                "Add more structured data markup",
                "Include more semantic keyword variations"
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"SEO analysis failed: {str(e)}")


@router.delete("/{content_id}")
def delete_content(
    *,
    db: Session = Depends(get_db),
    content_id: int,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Delete content"""
    content = db.query(Content).filter(Content.id == content_id).first()
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Check if user can delete (creator or workspace admin)
    if content.created_by_id != current_user.id:
        member = db.query(WorkspaceMember).filter(
            WorkspaceMember.workspace_id == content.workspace_id,
            WorkspaceMember.user_id == current_user.id
        ).first()
        if not member or not member.has_permission("generate_content"):
            raise HTTPException(status_code=403, detail="Permission denied")
    
    db.delete(content)
    db.commit()
    
    return {"message": "Content deleted successfully"}