"""Pydantic v2 request schemas."""

from datetime import date
from pydantic import StrictBool, ConfigDict
from typing import Annotated, Literal, Optional
from pydantic import BaseModel, Field, StringConstraints

StrippedTopic = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
QuizOptionIndex = Annotated[int, Field(ge=0, le=3)]
WeakTopicStr = Annotated[str, Field(max_length=200)]


class PlanCreate(BaseModel):
    """Payload for generating a new curriculum plan."""

    start_date: date | None = None
    days_per_week: int = Field(default=5,ge=1,le=7)
    hours_per_week: int = Field(default=5,ge=1,le=40)
    language: Literal["English","Hindi"] = "English"
    topic: StrippedTopic
    goal: str = Field(default="build a strong foundation", max_length=500)
    level: Literal["easy", "medium", "hard"]
    weeks: int = Field(..., ge=1, le=12)


class QuizSubmit(BaseModel):
    """Payload for submitting 5 multiple-choice answers for a week's quiz."""

    answers: list[QuizOptionIndex] = Field(..., min_length=5, max_length=5)


class AdaptRequest(BaseModel):
    """Payload for adapting remaining weeks after completing a week."""

    completed_week: int = Field(..., ge=1)
    score: Optional[int] = Field(default=None, ge=0, le=100)
    feedback: Literal["too_easy", "just_right", "too_hard"]
    weak_topics: list[WeakTopicStr] = Field(default_factory=list, max_length=10)


class PlanTitle(BaseModel):
    title: StrippedTopic


class WeekPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task_done: list[StrictBool] | None = Field(None,max_length=100)
    status: Literal["not_started","in_progress","completed"] | None = None
    notes: str | None = Field(None,max_length=5000)


class Regenerate(BaseModel):
    instruction: str = Field("",max_length=300)


class AcceptPreview(BaseModel):
    token: str = Field(min_length=1,max_length=100)
