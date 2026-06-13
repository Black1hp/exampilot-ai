from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class DocumentRecord(BaseModel):
    id: str
    filename: str
    content_type: str
    page_count: int
    word_count: int
    language_hint: Literal["arabic", "english", "mixed", "unknown"]
    text_preview: str
    text: str = Field(exclude=True)

    def without_full_text(self) -> "DocumentRecord":
        return self.model_copy(update={"text": ""})


class UploadResponse(BaseModel):
    document: DocumentRecord


class SummaryResponse(BaseModel):
    document_id: str
    title: str
    language: str
    overview: str
    key_points: list[str]
    terms: list[str]
    estimated_read_minutes: int


class Flashcard(BaseModel):
    id: str
    front: str
    back: str
    concept: str
    tags: list[str]
    difficulty: Literal["easy", "medium", "hard"]


class StudyAssetResponse(BaseModel):
    document_id: str
    kind: Literal["flashcards"]
    items: list[Flashcard]


class QuizQuestion(BaseModel):
    id: str
    prompt: str
    choices: list[str]
    answer: str
    explanation: str
    concept: str
    difficulty: Literal["easy", "medium", "hard"]


class Quiz(BaseModel):
    document_id: str
    title: str
    passing_score: int
    questions: list[QuizQuestion]


class RevisionTask(BaseModel):
    day: int
    date: date
    focus: str
    tasks: list[str]
    duration_minutes: int


class RevisionPlan(BaseModel):
    document_id: str
    exam_date: date
    days_until_exam: int
    tasks: list[RevisionTask]


class DifficultyReport(BaseModel):
    document_id: str
    score: int
    level: Literal["easy", "medium", "hard"]
    reasons: list[str]
    recommended_strategy: str


class TutorRequest(BaseModel):
    question: str
    language: Literal["auto", "english", "arabic"] = "auto"


class TutorResponse(BaseModel):
    document_id: str
    question: str
    answer: str
    follow_up_questions: list[str]
    cited_concepts: list[str]


class VoiceExplanation(BaseModel):
    document_id: str
    title: str
    language: Literal["arabic", "english", "mixed", "unknown"]
    script: str
    estimated_seconds: int
