from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.models.schemas import (
    DifficultyReport,
    DocumentRecord,
    Flashcard,
    Quiz,
    RevisionPlan,
    StudyAssetResponse,
    SummaryResponse,
    TutorRequest,
    TutorResponse,
    UploadResponse,
    VoiceExplanation,
)
from app.services.ai_providers import get_ai_provider
from app.services.document_processor import DocumentProcessingError, extract_document_text
from app.services.study_generator import (
    build_difficulty_report,
    build_flashcards,
    build_quiz,
    build_revision_plan,
    build_summary,
    build_tutor_response,
    build_voice_explanation,
)

app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DOCUMENTS: dict[str, DocumentRecord] = {}
SUMMARIES: dict[str, SummaryResponse] = {}
FLASHCARD_SETS: dict[str, StudyAssetResponse] = {}
QUIZZES: dict[str, Quiz] = {}


@app.on_event("startup")
def ensure_storage() -> None:
    settings.upload_dir.mkdir(parents=True, exist_ok=True)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


@app.post("/api/documents/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)) -> UploadResponse:
    extension = Path(file.filename or "").suffix.lower()
    if extension not in settings.allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(settings.allowed_extensions)}",
        )

    raw = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(raw) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_upload_mb} MB limit")

    document_id = str(uuid4())
    stored_name = f"{document_id}{extension}"
    stored_path = settings.upload_dir / stored_name
    stored_path.write_bytes(raw)

    try:
        extraction = extract_document_text(stored_path)
    except DocumentProcessingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    record = DocumentRecord(
        id=document_id,
        filename=file.filename or stored_name,
        content_type=file.content_type or "application/octet-stream",
        page_count=extraction.page_count,
        word_count=extraction.word_count,
        language_hint=extraction.language_hint,
        text_preview=extraction.text[:1200],
        text=extraction.text,
    )
    DOCUMENTS[document_id] = record

    return UploadResponse(document=record.without_full_text())


@app.get("/api/documents/{document_id}", response_model=DocumentRecord)
def get_document(document_id: str) -> DocumentRecord:
    record = DOCUMENTS.get(document_id)
    if not record:
        raise HTTPException(status_code=404, detail="Document not found")
    return record.without_full_text()


@app.post("/api/study/{document_id}/summary", response_model=SummaryResponse)
async def summarize_document(document_id: str) -> SummaryResponse:
    record = require_document(document_id)
    ai = get_ai_provider(settings.ai_provider)
    generated = await ai.summarize(record.text, language_hint=record.language_hint)
    summary = build_summary(record, generated)
    SUMMARIES[document_id] = summary
    return summary


@app.post("/api/study/{document_id}/flashcards", response_model=StudyAssetResponse)
def generate_flashcards(document_id: str) -> StudyAssetResponse:
    record = require_document(document_id)
    cards: list[Flashcard] = build_flashcards(record.text)
    response = StudyAssetResponse(document_id=document_id, kind="flashcards", items=cards)
    FLASHCARD_SETS[document_id] = response
    return response


@app.post("/api/study/{document_id}/quiz", response_model=Quiz)
def generate_quiz(document_id: str) -> Quiz:
    record = require_document(document_id)
    quiz = build_quiz(document_id, record.text)
    QUIZZES[document_id] = quiz
    return quiz


@app.get("/api/study/{document_id}/flashcards", response_model=StudyAssetResponse)
def get_flashcards(document_id: str) -> StudyAssetResponse:
    require_document(document_id)
    asset = FLASHCARD_SETS.get(document_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Flashcards have not been generated yet")
    return asset


@app.get("/api/study/{document_id}/quiz", response_model=Quiz)
def get_quiz(document_id: str) -> Quiz:
    require_document(document_id)
    quiz = QUIZZES.get(document_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz has not been generated yet")
    return quiz


@app.post("/api/study/{document_id}/roadmap", response_model=RevisionPlan)
def generate_roadmap(document_id: str, days_until_exam: int = 14) -> RevisionPlan:
    record = require_document(document_id)
    summary = SUMMARIES.get(document_id)
    return build_revision_plan(document_id, record, summary, days_until_exam)


@app.post("/api/study/{document_id}/difficulty", response_model=DifficultyReport)
def analyze_difficulty(document_id: str) -> DifficultyReport:
    record = require_document(document_id)
    return build_difficulty_report(document_id, record.text)


@app.post("/api/tutor/{document_id}/ask", response_model=TutorResponse)
def ask_tutor(document_id: str, request: TutorRequest) -> TutorResponse:
    record = require_document(document_id)
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question is required")
    language = record.language_hint if request.language == "auto" else request.language
    return build_tutor_response(document_id, record.text, request.question, language)


@app.post("/api/tutor/{document_id}/voice", response_model=VoiceExplanation)
def create_voice_explanation(document_id: str) -> VoiceExplanation:
    record = require_document(document_id)
    summary = SUMMARIES.get(document_id)
    return build_voice_explanation(document_id, record, summary)


def require_document(document_id: str) -> DocumentRecord:
    record = DOCUMENTS.get(document_id)
    if not record:
        raise HTTPException(status_code=404, detail="Document not found")
    return record
