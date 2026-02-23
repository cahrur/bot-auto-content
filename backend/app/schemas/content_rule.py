"""Content Rule schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class ContentRuleCreate(BaseModel):
    workspace_id: int
    brand_voice: Optional[str] = None
    tone: str = Field(default="professional", max_length=50)
    products_description: Optional[str] = None
    target_persona: Optional[str] = None
    pain_points: Optional[str] = None
    posting_goal: str = Field(default="engagement", max_length=50)
    banned_words: List[str] = Field(default_factory=list)
    cta_format: Optional[str] = None
    max_caption_length: int = Field(default=2000, ge=100, le=5000)
    language: str = Field(default="id", max_length=10)
    content_style: str = Field(default="storytelling", max_length=50)
    hook_template: Optional[str] = None
    engagement_cta: Optional[str] = None
    is_active: bool = True


class ContentRuleUpdate(BaseModel):
    brand_voice: Optional[str] = None
    tone: Optional[str] = None
    products_description: Optional[str] = None
    target_persona: Optional[str] = None
    pain_points: Optional[str] = None
    posting_goal: Optional[str] = None
    banned_words: Optional[List[str]] = None
    cta_format: Optional[str] = None
    max_caption_length: Optional[int] = Field(None, ge=100, le=5000)
    language: Optional[str] = None
    content_style: Optional[str] = None
    hook_template: Optional[str] = None
    engagement_cta: Optional[str] = None
    is_active: Optional[bool] = None


class ContentRuleResponse(BaseModel):
    id: int
    workspace_id: int
    brand_voice: Optional[str]
    tone: str
    products_description: Optional[str]
    target_persona: Optional[str]
    pain_points: Optional[str]
    posting_goal: str
    banned_words: List[str]
    cta_format: Optional[str]
    max_caption_length: int
    language: str
    content_style: str
    hook_template: Optional[str]
    engagement_cta: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
