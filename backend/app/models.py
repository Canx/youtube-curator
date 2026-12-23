from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class PillarCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    query: str = Field(..., min_length=2, max_length=200)
    description: str = Field("", max_length=300)


class PillarOut(PillarCreate):
    id: int


class RuleCreate(BaseModel):
    rule_type: Literal["keyword", "channel"]
    pattern: str = Field(..., min_length=2, max_length=120)
    category: Literal["toxic", "growth"]
    reason: str = Field("", max_length=200)


class RuleOut(RuleCreate):
    id: int


class ClassificationResult(BaseModel):
    label: Literal["growth", "neutral", "toxic"]
    score: int
    reasons: list[str]


class DiscoverRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=200)
    format: Literal["all", "shorts", "long"] = "all"
    language: str = "es"
    max_results: int = Field(12, ge=1, le=25)


class RateVideoRequest(BaseModel):
    video_id: str = Field(..., min_length=3)
    video_title: str = ""
    rating: Literal["like", "dislike", "none"]


class SubscribeRequest(BaseModel):
    channel_id: str = Field(..., min_length=3)
    channel_title: str = ""


class AddToPlaylistRequest(BaseModel):
    playlist_title: str = Field(..., min_length=2, max_length=120)
    video_id: str = Field(..., min_length=3)
    video_title: str = ""
    privacy_status: Literal["private", "unlisted", "public"] = "unlisted"


class ProfileAgeUpdate(BaseModel):
    age_group: Literal["6-9", "10-12", "13-15", "16+"]
    apply_preset: bool = False


class ProfileUpdate(BaseModel):
    display_name: str | None = Field(None, max_length=80)
    birth_date: str | None = Field(None, pattern=r"^(\d{4}-\d{2}-\d{2})?$")
    age_group: Literal["6-9", "10-12", "13-15", "16+"] | None = None
    apply_preset: bool = False
