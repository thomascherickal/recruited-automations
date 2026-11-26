"""Pydantic models shared by every chapter script."""
from pydantic import BaseModel, Field


class Positioning(BaseModel):
    niche: str
    audience: str
    proof_points: list[str] = Field(default_factory=list)
    headline: str


class FitScore(BaseModel):
    role: str
    match_score: int
    missing_skills: list[str] = Field(default_factory=list)
    pitch: str


class ProfileAudit(BaseModel):
    score: int
    issues: list[str] = Field(default_factory=list)
    fixes: list[str] = Field(default_factory=list)


class CaseStudy(BaseModel):
    title: str
    problem: str
    action: str
    result: str
    metrics: list[str] = Field(default_factory=list)


class InboxVerdict(BaseModel):
    keep: bool
    reason: str
    reply_draft: str = ""
