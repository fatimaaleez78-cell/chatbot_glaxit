import json
from typing import Any, List, Dict
from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func

from ....core.database import get_db
from ....core.deps import get_current_user, get_workspace_member, require_workspace_permission
from ....models.user import User
from ....models.workspace import WorkspaceMember
from ....models.analytics import AnalyticsData, VisibilityMetric, CompetitorAnalysis
from ....models.content import Content
from ....models.prompt import Prompt
from ....schemas.analytics import (
    AnalyticsData as AnalyticsDataSchema,
    VisibilityMetric as VisibilityMetricSchema,
    DashboardStats,
    PerformanceChart,
    AIEnginePerformance
)
from ....services.visibility_tracker import VisibilityTracker

router = APIRouter()
visibility_tracker = VisibilityTracker()


@router.get("/dashboard/{workspace_id}", response_model=DashboardStats)
def get_dashboard_stats(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    member: WorkspaceMember = Depends(get_workspace_member),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get dashboard overview statistics"""
    
    # Get basic counts
    total_prompts = db.query(Prompt).filter(Prompt.workspace_id == workspace_id).count()
    total_content = db.query(Content).filter(Content.workspace_id == workspace_id).count()
    
    # Get latest analytics data
    latest_analytics = db.query(AnalyticsData).filter(
        AnalyticsData.workspace_id == workspace_id
    ).order_by(AnalyticsData.date.desc()).first()
    
    # Calculate totals from content
    content_stats = db.query(
        func.sum(Content.impressions).label('total_impressions'),
        func.sum(Content.ai_mentions).label('total_ai_mentions'),
        func.avg(Content.seo_score).label('avg_seo_score')
    ).filter(Content.workspace_id == workspace_id).first()
    
    # Get visibility metrics
    visibility_score = latest_analytics.visibility_score if latest_analytics else 0.0
    seo_score = content_stats.avg_seo_score or 0.0
    
    return DashboardStats(
        total_prompts=total_prompts,
        total_content=total_content,
        total_impressions=content_stats.total_impressions or 0,
        total_ai_mentions=content_stats.total_ai_mentions or 0,
        visibility_score=visibility_score,
        seo_score=seo_score,
        prompts_used_this_month=current_user.prompts_used_this_month,
        content_generated_this_month=current_user.content_generated_this_month,
        prompt_limit=current_user.get_prompt_limit(),
        content_limit=current_user.get_content_limit()
    )


@router.get("/performance/{workspace_id}", response_model=PerformanceChart)
def get_performance_chart(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    days: int = 30,
    member: WorkspaceMember = Depends(require_workspace_permission("view_analytics")),
) -> Any:
    """Get performance chart data"""
    
    # Get analytics data for the last N days
    end_date = date.today()
    start_date = end_date - timedelta(days=days)
    
    analytics_data = db.query(AnalyticsData).filter(
        AnalyticsData.workspace_id == workspace_id,
        AnalyticsData.date >= start_date,
        AnalyticsData.date <= end_date
    ).order_by(AnalyticsData.date).all()
    
    # Prepare chart data
    labels = []
    visibility_scores = []
    seo_scores = []
    impressions = []
    ai_mentions = []
    
    for data in analytics_data:
        labels.append(data.date.strftime("%Y-%m-%d"))
        visibility_scores.append(data.visibility_score)
        seo_scores.append(data.seo_score)
        impressions.append(data.total_impressions)
        ai_mentions.append(data.chatgpt_mentions + data.perplexity_citations + data.ai_overview_impressions)
    
    datasets = [
        {
            "label": "Visibility Score",
            "data": visibility_scores,
            "borderColor": "rgb(75, 192, 192)",
            "backgroundColor": "rgba(75, 192, 192, 0.2)"
        },
        {
            "label": "SEO Score", 
            "data": seo_scores,
            "borderColor": "rgb(255, 99, 132)",
            "backgroundColor": "rgba(255, 99, 132, 0.2)"
        },
        {
            "label": "Impressions",
            "data": impressions,
            "borderColor": "rgb(54, 162, 235)",
            "backgroundColor": "rgba(54, 162, 235, 0.2)"
        },
        {
            "label": "AI Mentions",
            "data": ai_mentions,
            "borderColor": "rgb(255, 206, 86)",
            "backgroundColor": "rgba(255, 206, 86, 0.2)"
        }
    ]
    
    return PerformanceChart(
        labels=labels,
        datasets=datasets
    )


@router.get("/ai-engines/{workspace_id}", response_model=AIEnginePerformance)
def get_ai_engine_performance(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    member: WorkspaceMember = Depends(require_workspace_permission("view_analytics")),
) -> Any:
    """Get AI engine performance breakdown"""
    
    # Get latest analytics data
    latest_analytics = db.query(AnalyticsData).filter(
        AnalyticsData.workspace_id == workspace_id
    ).order_by(AnalyticsData.date.desc()).first()
    
    if not latest_analytics:
        return AIEnginePerformance(
            chatgpt_mentions=0,
            perplexity_citations=0,
            google_ai_impressions=0,
            total_mentions=0
        )
    
    total_mentions = (
        latest_analytics.chatgpt_mentions +
        latest_analytics.perplexity_citations +
        latest_analytics.ai_overview_impressions
    )
    
    return AIEnginePerformance(
        chatgpt_mentions=latest_analytics.chatgpt_mentions,
        perplexity_citations=latest_analytics.perplexity_citations,
        google_ai_impressions=latest_analytics.ai_overview_impressions,
        total_mentions=total_mentions
    )


@router.get("/visibility-metrics/{workspace_id}", response_model=List[VisibilityMetricSchema])
def get_visibility_metrics(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    skip: int = 0,
    limit: int = 100,
    ai_engine: str = None,
    member: WorkspaceMember = Depends(require_workspace_permission("view_analytics")),
) -> Any:
    """Get visibility metrics"""
    
    query = db.query(VisibilityMetric).filter(
        VisibilityMetric.workspace_id == workspace_id
    )
    
    if ai_engine:
        query = query.filter(VisibilityMetric.ai_engine == ai_engine)
    
    metrics = query.order_by(
        VisibilityMetric.measurement_date.desc()
    ).offset(skip).limit(limit).all()
    
    return metrics


@router.post("/track-visibility/{workspace_id}")
async def track_workspace_visibility(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    background_tasks: BackgroundTasks,
    keywords: List[str] = None,
    ai_engines: List[str] = None,
    member: WorkspaceMember = Depends(require_workspace_permission("view_analytics")),
) -> Any:
    """Track AI search visibility for workspace"""
    
    # Get workspace details
    workspace = member.workspace
    
    if not workspace.website_url:
        raise HTTPException(
            status_code=400,
            detail="Workspace must have a website URL configured"
        )
    
    # Use workspace keywords if not provided
    if not keywords:
        if workspace.target_keywords:
            keywords = json.loads(workspace.target_keywords)
        else:
            raise HTTPException(
                status_code=400,
                detail="No keywords provided and workspace has no target keywords configured"
            )
    
    try:
        # Track visibility
        visibility_results = await visibility_tracker.track_ai_visibility(
            brand_name=workspace.name,
            keywords=keywords,
            website_url=workspace.website_url,
            ai_engines=ai_engines
        )
        
        # Store results in database
        today = date.today()
        
        # Update or create analytics data
        analytics_data = db.query(AnalyticsData).filter(
            AnalyticsData.workspace_id == workspace_id,
            AnalyticsData.date == today
        ).first()
        
        if not analytics_data:
            analytics_data = AnalyticsData(
                workspace_id=workspace_id,
                date=today
            )
            db.add(analytics_data)
        
        # Update analytics with visibility results
        analytics_data.visibility_score = visibility_results.get("overall_visibility_score", 0)
        analytics_data.chatgpt_mentions = visibility_results.get("chatgpt", {}).get("mentions", 0)
        analytics_data.perplexity_citations = visibility_results.get("perplexity", {}).get("mentions", 0)
        analytics_data.ai_overview_impressions = visibility_results.get("google_ai_overview", {}).get("mentions", 0)
        
        # Store individual visibility metrics
        for engine, engine_data in visibility_results.items():
            if engine == "overall_visibility_score":
                continue
                
            for context in engine_data.get("contexts", []):
                visibility_metric = VisibilityMetric(
                    workspace_id=workspace_id,
                    keyword=context["keyword"],
                    ai_engine=engine,
                    is_mentioned=1,
                    mention_context=context["context"],
                    mention_sentiment=context["sentiment"],
                    measurement_date=today
                )
                db.add(visibility_metric)
        
        db.commit()
        
        return {
            "message": "Visibility tracking completed",
            "results": visibility_results,
            "metrics_stored": len([ctx for engine_data in visibility_results.values() 
                                  if isinstance(engine_data, dict) 
                                  for ctx in engine_data.get("contexts", [])])
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Visibility tracking failed: {str(e)}")


@router.post("/competitor-analysis/{workspace_id}")
async def analyze_competitors(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    competitors: List[str],
    keywords: List[str] = None,
    ai_engines: List[str] = None,
    member: WorkspaceMember = Depends(require_workspace_permission("view_analytics")),
) -> Any:
    """Analyze competitor visibility"""
    
    workspace = member.workspace
    
    # Use workspace keywords if not provided
    if not keywords:
        if workspace.target_keywords:
            keywords = json.loads(workspace.target_keywords)
        else:
            raise HTTPException(
                status_code=400,
                detail="No keywords provided and workspace has no target keywords configured"
            )
    
    try:
        # Analyze competitors
        competitor_results = await visibility_tracker.analyze_competitor_visibility(
            competitors=competitors,
            keywords=keywords,
            ai_engines=ai_engines
        )
        
        # Store competitor analysis results
        today = date.today()
        
        for competitor, results in competitor_results.items():
            if "error" in results:
                continue
                
            # Store or update competitor analysis
            analysis = db.query(CompetitorAnalysis).filter(
                CompetitorAnalysis.workspace_id == workspace_id,
                CompetitorAnalysis.competitor_domain == competitor,
                CompetitorAnalysis.analysis_date == today
            ).first()
            
            if not analysis:
                analysis = CompetitorAnalysis(
                    workspace_id=workspace_id,
                    competitor_domain=competitor,
                    analysis_date=today
                )
                db.add(analysis)
            
            # Update analysis data
            analysis.ai_visibility_score = results.get("overall_visibility_score", 0)
            analysis.chatgpt_mentions = results.get("chatgpt", {}).get("mentions", 0)
            analysis.perplexity_citations = results.get("perplexity", {}).get("mentions", 0)
            analysis.google_ai_mentions = results.get("google_ai_overview", {}).get("mentions", 0)
            analysis.total_ai_mentions = (
                analysis.chatgpt_mentions + 
                analysis.perplexity_citations + 
                analysis.google_ai_mentions
            )
            analysis.top_keywords = json.dumps(keywords)
        
        db.commit()
        
        return {
            "message": "Competitor analysis completed",
            "results": competitor_results,
            "competitors_analyzed": len([c for c in competitor_results.keys() 
                                       if "error" not in competitor_results[c]])
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Competitor analysis failed: {str(e)}")


@router.get("/reports/{workspace_id}")
def generate_visibility_report(
    *,
    db: Session = Depends(get_db),
    workspace_id: int,
    include_competitors: bool = False,
    member: WorkspaceMember = Depends(require_workspace_permission("view_analytics")),
) -> Any:
    """Generate comprehensive visibility report"""
    
    # Get latest analytics data
    latest_analytics = db.query(AnalyticsData).filter(
        AnalyticsData.workspace_id == workspace_id
    ).order_by(AnalyticsData.date.desc()).first()
    
    if not latest_analytics:
        raise HTTPException(
            status_code=404,
            detail="No analytics data found. Run visibility tracking first."
        )
    
    # Prepare visibility data for report
    visibility_data = {
        "overall_visibility_score": latest_analytics.visibility_score,
        "chatgpt": {
            "mentions": latest_analytics.chatgpt_mentions,
            "mention_rate": latest_analytics.chatgpt_mentions * 10  # Approximate
        },
        "perplexity": {
            "mentions": latest_analytics.perplexity_citations,
            "mention_rate": latest_analytics.perplexity_citations * 10
        },
        "google_ai_overview": {
            "mentions": latest_analytics.ai_overview_impressions,
            "mention_rate": latest_analytics.ai_overview_impressions * 10
        }
    }
    
    competitor_data = {}
    if include_competitors:
        # Get competitor analysis data
        competitor_analyses = db.query(CompetitorAnalysis).filter(
            CompetitorAnalysis.workspace_id == workspace_id
        ).order_by(CompetitorAnalysis.analysis_date.desc()).all()
        
        for analysis in competitor_analyses:
            competitor_data[analysis.competitor_domain] = {
                "overall_visibility_score": analysis.ai_visibility_score,
                "chatgpt": {"mentions": analysis.chatgpt_mentions},
                "perplexity": {"mentions": analysis.perplexity_citations},
                "google_ai_overview": {"mentions": analysis.google_ai_mentions}
            }
    
    # Generate report using visibility tracker
    report = visibility_tracker.generate_visibility_report(
        visibility_data=visibility_data,
        competitor_data=competitor_data if include_competitors else None
    )
    
    return {
        "report": report,
        "generated_at": datetime.utcnow().isoformat(),
        "workspace_id": workspace_id,
        "data_date": latest_analytics.date.isoformat()
    }