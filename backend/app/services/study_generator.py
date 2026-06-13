from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from datetime import date, timedelta

from app.models.schemas import (
    DifficultyReport,
    DocumentRecord,
    Flashcard,
    Quiz,
    QuizQuestion,
    RevisionPlan,
    RevisionTask,
    SummaryResponse,
    TutorResponse,
    VoiceExplanation,
)

STOPWORDS = {
    "the",
    "and",
    "for",
    "that",
    "with",
    "from",
    "this",
    "have",
    "are",
    "was",
    "were",
    "into",
    "your",
    "you",
    "can",
    "will",
    "على",
    "من",
    "في",
    "إلى",
    "عن",
    "هذا",
    "هذه",
    "ذلك",
}


def build_summary(record: DocumentRecord, generated_text: str) -> SummaryResponse:
    points = _bulletize(generated_text) or _important_sentences(record.text, 6)
    terms = _keywords(record.text, 8)
    overview = " ".join(points[:2]) if points else record.text_preview
    read_minutes = max(1, math.ceil(record.word_count / 220))
    return SummaryResponse(
        document_id=record.id,
        title=_title_from_filename(record.filename),
        language=record.language_hint,
        overview=overview[:700],
        key_points=points[:8],
        terms=terms,
        estimated_read_minutes=read_minutes,
    )


def build_flashcards(text: str, limit: int = 10) -> list[Flashcard]:
    sentences = _important_sentences(text, limit * 2)
    keywords = _keywords(text, limit * 2)
    cards: list[Flashcard] = []
    for index, sentence in enumerate(sentences[:limit]):
        term = keywords[index] if index < len(keywords) else f"Concept {index + 1}"
        cards.append(
            Flashcard(
                id=_asset_id("card", term, sentence),
                front=_flashcard_prompt(term, sentence),
                back=_clean_answer(sentence),
                concept=term,
                tags=_tags_for_sentence(sentence, keywords),
                difficulty=_difficulty_for_sentence(sentence),
            )
        )
    return cards


def build_quiz(document_id: str, text: str, limit: int = 5) -> Quiz:
    sentences = _important_sentences(text, limit * 2)
    keywords = _keywords(text, limit + 8)
    questions: list[QuizQuestion] = []
    for index, sentence in enumerate(sentences[:limit]):
        answer = keywords[index] if index < len(keywords) else "main concept"
        distractors = [term for term in keywords if term != answer][:3]
        while len(distractors) < 3:
            distractors.append(f"related idea {len(distractors) + 1}")
        choices = _rotate_choices([answer, *distractors][:4], index)
        questions.append(
            QuizQuestion(
                id=_asset_id("quiz", answer, sentence),
                prompt=f"Which concept best matches this idea: {_clean_answer(sentence)[:180]}?",
                choices=choices,
                answer=answer,
                explanation=_clean_answer(sentence),
                concept=answer,
                difficulty=_difficulty_for_sentence(sentence),
            )
        )
    return Quiz(
        document_id=document_id,
        title="Generated Exam Check",
        passing_score=max(1, math.ceil(len(questions) * 0.7)),
        questions=questions,
    )


def build_revision_plan(
    document_id: str,
    record: DocumentRecord,
    summary: SummaryResponse | None,
    days_until_exam: int,
) -> RevisionPlan:
    safe_days = max(1, min(days_until_exam, 60))
    exam_date = date.today() + timedelta(days=safe_days)
    points = summary.key_points if summary else _important_sentences(record.text, 8)
    tasks: list[RevisionTask] = []
    for day in range(1, min(safe_days, 7) + 1):
        focus = points[(day - 1) % max(len(points), 1)] if points else "Core concepts"
        tasks.append(
            RevisionTask(
                day=day,
                date=date.today() + timedelta(days=day - 1),
                focus=focus[:120],
                tasks=[
                    "Review the summary and mark weak sections.",
                    "Answer one quiz set without notes.",
                    "Revise missed concepts with flashcards.",
                ],
                duration_minutes=35 if day < safe_days else 50,
            )
        )
    return RevisionPlan(document_id=document_id, exam_date=exam_date, days_until_exam=safe_days, tasks=tasks)


def build_difficulty_report(document_id: str, text: str) -> DifficultyReport:
    words = re.findall(r"\S+", text)
    sentences = [s for s in re.split(r"(?<=[.!?؟])\s+", text) if s.strip()]
    avg_sentence = len(words) / max(len(sentences), 1)
    long_words = len([word for word in words if len(word) > 10])
    score = min(100, int(avg_sentence * 2 + long_words / max(len(words), 1) * 100))
    level = "hard" if score >= 70 else "medium" if score >= 40 else "easy"
    reasons = [
        f"Average sentence length is {avg_sentence:.1f} words.",
        f"{long_words} long technical-looking terms were detected.",
        f"The source contains {len(words)} words across {len(sentences)} sentence-like units.",
    ]
    strategy = {
        "easy": "Use quick recall drills and one timed quiz session.",
        "medium": "Split the material into concepts, examples, and formulas before testing.",
        "hard": "Use shorter study blocks, define terms first, then solve practice questions twice.",
    }[level]
    return DifficultyReport(document_id=document_id, score=score, level=level, reasons=reasons, recommended_strategy=strategy)


def build_tutor_response(document_id: str, text: str, question: str, language_hint: str) -> TutorResponse:
    keywords = _keywords(text, 8)
    relevant = _relevant_sentences(text, question, 3) or _important_sentences(text, 3)
    arabic = language_hint == "arabic" or re.search(r"[\u0600-\u06ff]", question)
    if arabic:
        answer = " ".join(
            [
                "الإجابة المختصرة:",
                " ".join(_clean_answer(sentence) for sentence in relevant),
                "ركز على المصطلحات الأساسية ثم اختبر نفسك بسؤال تطبيقي.",
            ]
        )
        follow_ups = [
            "هل يمكنك شرح الفكرة بمثال؟",
            "ما المصطلح الذي يجب حفظه هنا؟",
            "ما السؤال المتوقع في الامتحان؟",
        ]
    else:
        answer = " ".join(
            [
                "Short answer:",
                " ".join(_clean_answer(sentence) for sentence in relevant),
                "Focus on the key terms first, then test yourself with one applied question.",
            ]
        )
        follow_ups = [
            "Can you explain it with an example?",
            "Which term should I memorize here?",
            "What exam question is likely from this topic?",
        ]
    return TutorResponse(
        document_id=document_id,
        question=question,
        answer=answer,
        follow_up_questions=follow_ups,
        cited_concepts=keywords[:5],
    )


def build_voice_explanation(document_id: str, record: DocumentRecord, summary: SummaryResponse | None) -> VoiceExplanation:
    points = summary.key_points if summary else _important_sentences(record.text, 5)
    arabic = record.language_hint == "arabic"
    if arabic:
        intro = f"شرح صوتي سريع لملف {record.filename}."
        outro = "بعد الاستماع، راجع البطاقات التعليمية ثم أجب عن الاختبار."
    else:
        intro = f"Quick voice explanation for {record.filename}."
        outro = "After listening, review the flashcards and take the quiz."
    script = " ".join([intro, *[_clean_answer(point) for point in points[:5]], outro])
    seconds = max(20, math.ceil(len(script.split()) / 2.4))
    return VoiceExplanation(
        document_id=document_id,
        title=_title_from_filename(record.filename),
        language=record.language_hint,
        script=script,
        estimated_seconds=seconds,
    )


def _important_sentences(text: str, limit: int) -> list[str]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?؟])\s+", text) if len(s.strip()) > 35]
    ranked = sorted(sentences, key=_sentence_score, reverse=True)
    return ranked[:limit]


def _relevant_sentences(text: str, question: str, limit: int) -> list[str]:
    question_terms = {
        token.lower()
        for token in re.findall(r"[\w\u0600-\u06ff]{4,}", question)
        if token.lower() not in STOPWORDS
    }
    if not question_terms:
        return []
    sentences = [s.strip() for s in re.split(r"(?<=[.!?؟])\s+", text) if len(s.strip()) > 24]
    scored = []
    for sentence in sentences:
        lowered = sentence.lower()
        overlap = sum(1 for term in question_terms if term in lowered)
        if overlap:
            scored.append((overlap, len(sentence), sentence))
    return [sentence for _, _, sentence in sorted(scored, reverse=True)[:limit]]


def _keywords(text: str, limit: int) -> list[str]:
    tokens = [token.lower() for token in re.findall(r"[\w\u0600-\u06ff]{4,}", text)]
    counts = Counter(token for token in tokens if token not in STOPWORDS)
    return [term for term, _ in counts.most_common(limit)]


def _bulletize(text: str) -> list[str]:
    lines = [line.strip(" -\t") for line in text.splitlines()]
    return [line for line in lines if len(line) > 12]


def _difficulty_for_sentence(sentence: str) -> str:
    if len(sentence) > 180:
        return "hard"
    if len(sentence) > 100:
        return "medium"
    return "easy"


def _title_from_filename(filename: str) -> str:
    return re.sub(r"[_-]+", " ", filename.rsplit(".", 1)[0]).strip().title() or "Study Material"


def _sentence_score(sentence: str) -> tuple[int, int]:
    tokens = re.findall(r"[\w\u0600-\u06ff]{4,}", sentence)
    technical_terms = [token for token in tokens if token.lower() not in STOPWORDS and len(token) > 6]
    has_exam_signal = bool(re.search(r"\b(define|explain|compare|because|therefore|causes?|results?|function|process|مقارنة|اشرح|عرف)\b", sentence, re.I))
    return (len(technical_terms) + int(has_exam_signal) * 3, min(len(sentence), 220))


def _flashcard_prompt(term: str, sentence: str) -> str:
    if re.search(r"[\u0600-\u06ff]", sentence):
        return f"ما الفكرة الأساسية المرتبطة بـ {term}؟"
    return f"What is the key exam idea behind {term}?"


def _clean_answer(sentence: str) -> str:
    cleaned = re.sub(r"\s+", " ", sentence).strip()
    return cleaned.rstrip(" .") + "."


def _tags_for_sentence(sentence: str, keywords: list[str]) -> list[str]:
    lowered = sentence.lower()
    tags = [term for term in keywords if term in lowered][:3]
    return tags or keywords[:2]


def _rotate_choices(choices: list[str], offset: int) -> list[str]:
    if not choices:
        return choices
    shift = offset % len(choices)
    return choices[shift:] + choices[:shift]


def _asset_id(prefix: str, concept: str, body: str) -> str:
    digest = hashlib.sha1(f"{concept}:{body}".encode("utf-8")).hexdigest()[:10]
    return f"{prefix}_{digest}"
