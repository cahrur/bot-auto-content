"""Analytics router — post insights, summary stats, and AI suggestions."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from app.helpers.settings_reader import get_ai_settings
from pydantic import BaseModel
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.draft_post import DraftPost
from app.models.post_insight import PostInsight
from app.models.user import User
from app.services.ai_service import AIService

router = APIRouter()


# ---- Schemas ----

class InsightOut(BaseModel):
    id: int
    draft_post_id: int
    facebook_post_id: Optional[str] = None
    impressions: int = 0
    reach: int = 0
    engaged_users: int = 0
    clicks: int = 0
    shares: int = 0
    comments: int = 0
    reactions_total: int = 0
    reactions_like: int = 0
    reactions_love: int = 0
    reactions_haha: int = 0
    reactions_wow: int = 0
    reactions_sad: int = 0
    reactions_angry: int = 0
    engagement_rate: float = 0.0
    performance_score: float = 0.0
    # Include post content for display
    post_message: Optional[str] = None
    post_status: Optional[str] = None

    class Config:
        from_attributes = True


class AnalyticsSummary(BaseModel):
    total_posts: int = 0
    total_impressions: int = 0
    total_reach: int = 0
    total_engaged: int = 0
    total_reactions: int = 0
    total_shares: int = 0
    total_comments: int = 0
    avg_engagement_rate: float = 0.0
    avg_performance_score: float = 0.0
    best_post_id: Optional[int] = None
    best_post_message: Optional[str] = None
    best_post_score: float = 0.0


class AISuggestion(BaseModel):
    suggestions: list
    based_on_posts: int
    model: str


# ---- Endpoints ----

@router.get("/insights", response_model=List[InsightOut])
async def get_insights(
    workspace_id: Optional[int] = None,
    sort_by: str = Query("performance_score", regex="^(performance_score|impressions|reach|engagement_rate)$"),
    limit: int = Query(20, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get post insights sorted by performance."""
    query = (
        select(PostInsight, DraftPost.message, DraftPost.status)
        .join(DraftPost, DraftPost.id == PostInsight.draft_post_id)
    )

    if workspace_id:
        query = query.where(DraftPost.workspace_id == workspace_id)

    sort_col = getattr(PostInsight, sort_by, PostInsight.performance_score)
    query = query.order_by(desc(sort_col)).limit(limit)

    result = await db.execute(query)
    rows = result.all()

    return [
        InsightOut(
            id=insight.id,
            draft_post_id=insight.draft_post_id,
            facebook_post_id=insight.facebook_post_id,
            impressions=insight.impressions,
            reach=insight.reach,
            engaged_users=insight.engaged_users,
            clicks=insight.clicks,
            shares=insight.shares,
            comments=insight.comments,
            reactions_total=insight.reactions_total,
            reactions_like=insight.reactions_like,
            reactions_love=insight.reactions_love,
            reactions_haha=insight.reactions_haha,
            reactions_wow=insight.reactions_wow,
            reactions_sad=insight.reactions_sad,
            reactions_angry=insight.reactions_angry,
            engagement_rate=insight.engagement_rate,
            performance_score=insight.performance_score,
            post_message=message,
            post_status=status,
        )
        for insight, message, status in rows
    ]


@router.get("/summary", response_model=AnalyticsSummary)
async def get_summary(
    workspace_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get aggregated analytics summary."""
    query = select(
        func.count(PostInsight.id),
        func.coalesce(func.sum(PostInsight.impressions), 0),
        func.coalesce(func.sum(PostInsight.reach), 0),
        func.coalesce(func.sum(PostInsight.engaged_users), 0),
        func.coalesce(func.sum(PostInsight.reactions_total), 0),
        func.coalesce(func.sum(PostInsight.shares), 0),
        func.coalesce(func.sum(PostInsight.comments), 0),
        func.coalesce(func.avg(PostInsight.engagement_rate), 0),
        func.coalesce(func.avg(PostInsight.performance_score), 0),
    )

    if workspace_id:
        query = query.join(DraftPost, DraftPost.id == PostInsight.draft_post_id).where(
            DraftPost.workspace_id == workspace_id
        )

    result = await db.execute(query)
    row = result.one()

    # Get best performing post
    best_query = (
        select(PostInsight, DraftPost.message)
        .join(DraftPost, DraftPost.id == PostInsight.draft_post_id)
        .order_by(desc(PostInsight.performance_score))
        .limit(1)
    )
    if workspace_id:
        best_query = best_query.where(DraftPost.workspace_id == workspace_id)

    best_result = await db.execute(best_query)
    best_row = best_result.first()

    return AnalyticsSummary(
        total_posts=row[0],
        total_impressions=row[1],
        total_reach=row[2],
        total_engaged=row[3],
        total_reactions=row[4],
        total_shares=row[5],
        total_comments=row[6],
        avg_engagement_rate=round(float(row[7]), 2),
        avg_performance_score=round(float(row[8]), 2),
        best_post_id=best_row[0].draft_post_id if best_row else None,
        best_post_message=best_row[1][:200] if best_row else None,
        best_post_score=best_row[0].performance_score if best_row else 0,
    )


@router.get("/ai-suggestions", response_model=AISuggestion)
async def get_ai_suggestions(
    workspace_id: Optional[int] = None,
    topic: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get AI-powered content suggestions based on top-performing posts.
    Uses the best performing posts as context to generate new content ideas.
    """
    # Get top 5 performing posts
    top_query = (
        select(PostInsight, DraftPost.message)
        .join(DraftPost, DraftPost.id == PostInsight.draft_post_id)
        .where(PostInsight.performance_score > 0)
        .order_by(desc(PostInsight.performance_score))
        .limit(5)
    )
    if workspace_id:
        top_query = top_query.where(DraftPost.workspace_id == workspace_id)

    result = await db.execute(top_query)
    top_posts = result.all()

    if not top_posts:
        return AISuggestion(
            suggestions=[{
                "message": "Belum ada data insights. Publish beberapa post dulu dan tunggu insights terkumpul.",
                "reasoning": "Data belum tersedia",
            }],
            based_on_posts=0,
            model="none",
        )

    # Build context from top posts
    top_context = "\n\n".join([
        f"POST #{i+1} (Score: {insight.performance_score}, "
        f"Reach: {insight.reach}, Engagement: {insight.engagement_rate}%):\n"
        f"{message[:300]}"
        for i, (insight, message) in enumerate(top_posts)
    ])

    # Generate AI suggestions
    ai_cfg = await get_ai_settings(db)
    if not ai_cfg["api_key"]:
        raise HTTPException(
            status_code=400,
            detail="AI API Key belum dikonfigurasi. Isi di Settings → AI / LLM.",
        )
    ai = AIService(
        base_url=ai_cfg["base_url"],
        api_key=ai_cfg["api_key"],
        model=ai_cfg["model"],
    )

    topic_hint = f'\nTopik yang diminta: "{topic}"' if topic else ""

    system_prompt = """Kamu adalah content strategist yang menganalisa performa konten Facebook Page.
Berdasarkan data konten yang performa tinggi, kamu memberikan saran konten baru yang bisa mendapatkan engagement lebih tinggi.

Output HARUS dalam format JSON:
{
  "suggestions": [
    {
      "message": "contoh caption lengkap yang disarankan",
      "reasoning": "alasan kenapa konten ini berpotensi perform baik",
      "type": "text|link|photo",
      "best_time": "saran waktu posting",
      "hashtags": ["hashtag1", "hashtag2"]
    }
  ]
}"""

    user_prompt = f"""Berikut adalah 5 konten dengan performa TERBAIK:

{top_context}

Berdasarkan pola dan gaya konten di atas, buatkan 3 saran konten BARU yang berpotensi mendapat engagement tinggi.{topic_hint}

Analisa:
1. Pola apa yang membuat konten di atas perform baik? (panjang, tone, format, CTA)
2. Buatkan 3 variasi konten baru berdasarkan pola tersebut
3. Sertakan alasan untuk setiap saran"""

    try:
        raw_response = await ai._call_api(system_prompt, user_prompt)
        parsed = ai._parse_response(raw_response)

        return AISuggestion(
            suggestions=parsed.get("suggestions", []),
            based_on_posts=len(top_posts),
            model=ai.model,
        )
    except Exception as e:
        return AISuggestion(
            suggestions=[{"message": f"Gagal generate saran: {str(e)}", "reasoning": "Error"}],
            based_on_posts=len(top_posts),
            model=ai.model if ai else "unknown",
        )
