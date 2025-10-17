import json
from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from ....core.database import get_db
from ....core.deps import get_current_user, get_workspace_member, require_workspace_permission
from ....models.user import User
from ....models.prompt import Prompt, PromptVariant, AIEngine
from ....models.workspace import WorkspaceMember
from ....schemas.prompt import (
    Prompt as PromptSchema,
    PromptCreate,
    PromptUpdate,
    PromptVariant as PromptVariantSchema,
    PromptVariantCreate,
    PromptVariantUpdate
)
from ....services.prompt_optimizer import PromptOptimizer

router = APIRouter()
prompt_optimizer = PromptOptimizer()


@router.post("/", response_model=PromptSchema)
def create_prompt(
    *,
    db: Session = Depends(get_db),
    prompt_in: PromptCreate,
    current_user: User = Depends(get_current_user),
    member: WorkspaceMember = Depends(require_workspace_permission("create_prompts")),
) -> Any:
    """Create new prompt"""
    # Check usage limits
    if not current_user.can_generate_prompt():
        raise HTTPException(
            status_code=429,
            detail=f"Monthly prompt limit reached ({current_user.get_prompt_limit()})"
        )
    
    prompt = Prompt(
        **prompt_in.dict(exclude={"workspace_id"}),
        workspace_id=prompt_in.workspace_id,
        created_by_id=current_user.id
    )
    db.add(prompt)
    
    # Update user usage
    current_user.prompts_used_this_month += 1
    
    db.commit()
    db.refresh(prompt)
    return prompt


@router.get("/workspace/{workspace_id}", response_model=List[PromptSchema])
def read_workspace_prompts(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    skip: int = 0,
    limit: int = 100,
    member: WorkspaceMember = Depends(get_workspace_member),
) -> Any:
    """Get prompts for workspace"""
    prompts = db.query(Prompt).filter(
        Prompt.workspace_id == workspace_id
    ).offset(skip).limit(limit).all()
    return prompts


@router.get("/{prompt_id}", response_model=PromptSchema)
def read_prompt(
    *,
    db: Session = Depends(get_db),
    prompt_id: int,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get prompt by ID"""
    prompt = db.query(Prompt).filter(Prompt.id == prompt_id).first()
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    # Check access through workspace membership
    member = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == prompt.workspace_id,
        WorkspaceMember.user_id == current_user.id
    ).first()
    
    if not member and prompt.workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return prompt


@router.put("/{prompt_id}", response_model=PromptSchema)
def update_prompt(
    *,
    db: Session = Depends(get_db),
    prompt_id: int,
    prompt_in: PromptUpdate,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Update prompt"""
    prompt = db.query(Prompt).filter(Prompt.id == prompt_id).first()
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    # Check if user can edit (creator or workspace admin)
    if prompt.created_by_id != current_user.id:
        member = db.query(WorkspaceMember).filter(
            WorkspaceMember.workspace_id == prompt.workspace_id,
            WorkspaceMember.user_id == current_user.id
        ).first()
        if not member or not member.has_permission("create_prompts"):
            raise HTTPException(status_code=403, detail="Permission denied")
    
    update_data = prompt_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(prompt, field, value)
    
    db.commit()
    db.refresh(prompt)
    return prompt


@router.post("/{prompt_id}/optimize")
async def optimize_prompt(
    *,
    db: Session = Depends(get_db),
    prompt_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Generate optimized variants for prompt"""
    prompt = db.query(Prompt).filter(Prompt.id == prompt_id).first()
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    # Check access
    if prompt.created_by_id != current_user.id:
        member = db.query(WorkspaceMember).filter(
            WorkspaceMember.workspace_id == prompt.workspace_id,
            WorkspaceMember.user_id == current_user.id
        ).first()
        if not member or not member.has_permission("create_prompts"):
            raise HTTPException(status_code=403, detail="Permission denied")
    
    # Parse data
    keywords = json.loads(prompt.keywords) if prompt.keywords else []
    target_engines = [AIEngine(engine) for engine in json.loads(prompt.target_engines)] if prompt.target_engines else [AIEngine.CHATGPT]
    
    # Generate optimized variants
    try:
        optimized_variants = await prompt_optimizer.optimize_prompt_for_engines(
            base_prompt=prompt.base_prompt,
            keywords=keywords,
            target_engines=target_engines,
            industry=prompt.industry,
            target_audience=prompt.target_audience
        )
        
        # Save variants to database
        created_variants = []
        for engine, variants in optimized_variants.items():
            for variant_text in variants:
                variant = PromptVariant(
                    prompt_id=prompt.id,
                    variant_text=variant_text,
                    target_engine=engine,
                    optimization_notes="Auto-generated optimization"
                )
                db.add(variant)
                created_variants.append(variant)
        
        # Update prompt stats
        prompt.total_variants = len(created_variants)
        
        db.commit()
        
        return {
            "message": "Prompt optimization completed",
            "variants_created": len(created_variants),
            "engines_optimized": list(optimized_variants.keys())
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")


@router.get("/{prompt_id}/variants", response_model=List[PromptVariantSchema])
def read_prompt_variants(
    *,
    db: Session = Depends(get_db),
    prompt_id: int,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get variants for prompt"""
    prompt = db.query(Prompt).filter(Prompt.id == prompt_id).first()
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    # Check access
    member = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == prompt.workspace_id,
        WorkspaceMember.user_id == current_user.id
    ).first()
    
    if not member and prompt.workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    variants = db.query(PromptVariant).filter(
        PromptVariant.prompt_id == prompt_id
    ).all()
    return variants


@router.post("/variants", response_model=PromptVariantSchema)
def create_prompt_variant(
    *,
    db: Session = Depends(get_db),
    variant_in: PromptVariantCreate,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Create new prompt variant"""
    # Check if prompt exists and user has access
    prompt = db.query(Prompt).filter(Prompt.id == variant_in.prompt_id).first()
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    # Check permissions
    if prompt.created_by_id != current_user.id:
        member = db.query(WorkspaceMember).filter(
            WorkspaceMember.workspace_id == prompt.workspace_id,
            WorkspaceMember.user_id == current_user.id
        ).first()
        if not member or not member.has_permission("create_prompts"):
            raise HTTPException(status_code=403, detail="Permission denied")
    
    variant = PromptVariant(**variant_in.dict())
    db.add(variant)
    
    # Update prompt stats
    prompt.total_variants += 1
    
    db.commit()
    db.refresh(variant)
    return variant


@router.put("/variants/{variant_id}", response_model=PromptVariantSchema)
def update_prompt_variant(
    *,
    db: Session = Depends(get_db),
    variant_id: int,
    variant_in: PromptVariantUpdate,
    current_user: User = Depends(get_current_user),
) -> Any:
    """Update prompt variant"""
    variant = db.query(PromptVariant).filter(PromptVariant.id == variant_id).first()
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")
    
    # Check permissions through prompt
    prompt = variant.prompt
    if prompt.created_by_id != current_user.id:
        member = db.query(WorkspaceMember).filter(
            WorkspaceMember.workspace_id == prompt.workspace_id,
            WorkspaceMember.user_id == current_user.id
        ).first()
        if not member or not member.has_permission("create_prompts"):
            raise HTTPException(status_code=403, detail="Permission denied")
    
    update_data = variant_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(variant, field, value)
    
    # Update prompt's best performance if this variant is better
    if "performance_score" in update_data:
        if variant.performance_score > prompt.best_performance_score:
            prompt.best_performance_score = variant.performance_score
    
    db.commit()
    db.refresh(variant)
    return variant