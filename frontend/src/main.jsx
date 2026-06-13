import React, { useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BookOpen,
  Brain,
  CalendarDays,
  CheckCircle2,
  FileUp,
  Gauge,
  GraduationCap,
  Languages,
  Loader2,
  Mic2,
  NotebookTabs,
  Play,
  RotateCcw,
  Send,
  Sparkles,
  Volume2,
  XCircle
} from "lucide-react";
import "./styles.css";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000";

function App() {
  const [document, setDocument] = useState(null);
  const [summary, setSummary] = useState(null);
  const [flashcards, setFlashcards] = useState([]);
  const [quiz, setQuiz] = useState([]);
  const [roadmap, setRoadmap] = useState([]);
  const [difficulty, setDifficulty] = useState(null);
  const [tutorAnswer, setTutorAnswer] = useState(null);
  const [voiceExplanation, setVoiceExplanation] = useState(null);
  const [activeTab, setActiveTab] = useState("summary");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [examDate, setExamDate] = useState(getDefaultExamDate());

  const daysUntilExam = useMemo(() => {
    const today = new Date();
    const target = new Date(`${examDate}T00:00:00`);
    const diff = Math.ceil((target - today) / 86400000);
    return Math.max(1, diff);
  }, [examDate]);

  async function uploadFile(file) {
    setError("");
    setBusy("upload");
    const formData = new FormData();
    formData.append("file", file);
    try {
      const response = await fetch(`${API_BASE}/api/documents/upload`, {
        method: "POST",
        body: formData
      });
      const payload = await parseResponse(response);
      setDocument(payload.document);
      setSummary(null);
      setFlashcards([]);
      setQuiz([]);
      setRoadmap([]);
      setDifficulty(null);
      setTutorAnswer(null);
      setVoiceExplanation(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function runAction(action) {
    if (!document) return;
    setError("");
    setBusy(action);
    try {
      if (action === "summary") {
        const payload = await post(`/api/study/${document.id}/summary`);
        setSummary(payload);
        setActiveTab("summary");
      }
      if (action === "flashcards") {
        const payload = await post(`/api/study/${document.id}/flashcards`);
        setFlashcards(payload.items || []);
        setActiveTab("flashcards");
      }
      if (action === "quiz") {
        const payload = await post(`/api/study/${document.id}/quiz`);
        setQuiz(payload.questions || []);
        setActiveTab("quiz");
      }
      if (action === "roadmap") {
        const payload = await post(`/api/study/${document.id}/roadmap?days_until_exam=${daysUntilExam}`);
        setRoadmap(payload.tasks || []);
        setActiveTab("roadmap");
      }
      if (action === "difficulty") {
        const payload = await post(`/api/study/${document.id}/difficulty`);
        setDifficulty(payload);
        setActiveTab("difficulty");
      }
      if (action === "voice") {
        const payload = await post(`/api/tutor/${document.id}/voice`);
        setVoiceExplanation(payload);
        speak(payload.script, payload.language);
        setActiveTab("tutor");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function askTutor(question) {
    if (!document) return;
    setError("");
    setBusy("tutor");
    try {
      const payload = await postJson(`/api/tutor/${document.id}/ask`, { question, language: "auto" });
      setTutorAnswer(payload);
      setActiveTab("tutor");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <GraduationCap size={24} />
          </div>
          <div>
            <h1>ExamPilot AI</h1>
            <p>Black1hp</p>
          </div>
        </div>

        <nav className="nav">
          <NavItem icon={<BookOpen size={18} />} label="Summary" active={activeTab === "summary"} onClick={() => setActiveTab("summary")} />
          <NavItem icon={<NotebookTabs size={18} />} label="Flashcards" active={activeTab === "flashcards"} onClick={() => setActiveTab("flashcards")} />
          <NavItem icon={<Brain size={18} />} label="Quiz" active={activeTab === "quiz"} onClick={() => setActiveTab("quiz")} />
          <NavItem icon={<Sparkles size={18} />} label="Tutor" active={activeTab === "tutor"} onClick={() => setActiveTab("tutor")} />
          <NavItem icon={<CalendarDays size={18} />} label="Roadmap" active={activeTab === "roadmap"} onClick={() => setActiveTab("roadmap")} />
          <NavItem icon={<Gauge size={18} />} label="Difficulty" active={activeTab === "difficulty"} onClick={() => setActiveTab("difficulty")} />
        </nav>

        <section className="countdown">
          <div className="countdown-icon"><CalendarDays size={18} /></div>
          <label htmlFor="exam-date">Exam date</label>
          <input id="exam-date" type="date" value={examDate} onChange={(event) => setExamDate(event.target.value)} />
          <strong>{daysUntilExam} days</strong>
        </section>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div>
            <p className="eyebrow">Study material to exam-ready assets</p>
            <h2>Convert notes into a complete revision session</h2>
          </div>
          <div className="badges">
            <span><Languages size={15} /> Arabic support</span>
            <span><Mic2 size={15} /> Voice ready</span>
          </div>
        </header>

        <UploadPanel document={document} busy={busy === "upload"} onUpload={uploadFile} />

        {error ? <div className="error">{error}</div> : null}

        <section className="actions">
          <ActionButton icon={<Sparkles size={17} />} label="Summarize" busy={busy === "summary"} disabled={!document || busy} onClick={() => runAction("summary")} />
          <ActionButton icon={<NotebookTabs size={17} />} label="Flashcards" busy={busy === "flashcards"} disabled={!document || busy} onClick={() => runAction("flashcards")} />
          <ActionButton icon={<Brain size={17} />} label="Quiz" busy={busy === "quiz"} disabled={!document || busy} onClick={() => runAction("quiz")} />
          <ActionButton icon={<Volume2 size={17} />} label="Voice" busy={busy === "voice"} disabled={!document || busy} onClick={() => runAction("voice")} />
          <ActionButton icon={<CalendarDays size={17} />} label="Roadmap" busy={busy === "roadmap"} disabled={!document || busy} onClick={() => runAction("roadmap")} />
          <ActionButton icon={<Gauge size={17} />} label="Analyze" busy={busy === "difficulty"} disabled={!document || busy} onClick={() => runAction("difficulty")} />
        </section>

        <ContentPanel
          activeTab={activeTab}
          summary={summary}
          flashcards={flashcards}
          quiz={quiz}
          roadmap={roadmap}
          difficulty={difficulty}
          tutorAnswer={tutorAnswer}
          voiceExplanation={voiceExplanation}
          busy={busy === "tutor"}
          onAskTutor={askTutor}
          document={document}
        />
      </section>
    </main>
  );
}

function NavItem({ icon, label, active, onClick }) {
  return (
    <button className={active ? "nav-item active" : "nav-item"} onClick={onClick}>
      {icon}
      <span>{label}</span>
    </button>
  );
}

function UploadPanel({ document, busy, onUpload }) {
  return (
    <section className="upload-band">
      <label className="dropzone">
        <input
          type="file"
          accept=".pdf,.ppt,.pptx,application/pdf,application/vnd.ms-powerpoint,application/vnd.openxmlformats-officedocument.presentationml.presentation"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) onUpload(file);
          }}
        />
        <span className="upload-icon">{busy ? <Loader2 className="spin" size={24} /> : <FileUp size={24} />}</span>
        <span className="upload-copy">
          <strong>{document ? document.filename : "Upload a PDF or PowerPoint"}</strong>
          <small>
            {document
              ? `${document.word_count} words, ${document.page_count} pages or slides, ${document.language_hint}`
              : "ExamPilot extracts the text and prepares study outputs."}
          </small>
        </span>
      </label>
      <div className="preview">
        <strong>Preview</strong>
        <p>{document?.text_preview || "Your extracted study material preview will appear here after upload."}</p>
      </div>
    </section>
  );
}

function ActionButton({ icon, label, busy, disabled, onClick }) {
  return (
    <button className="action-button" disabled={disabled} onClick={onClick}>
      {busy ? <Loader2 className="spin" size={17} /> : icon}
      <span>{label}</span>
    </button>
  );
}

function ContentPanel({ activeTab, summary, flashcards, quiz, roadmap, difficulty, tutorAnswer, voiceExplanation, busy, onAskTutor, document }) {
  if (!document) {
    return <EmptyState />;
  }

  if (activeTab === "summary") {
    return (
      <section className="content-grid">
        <article className="primary-panel">
          <h3>{summary?.title || "Summary"}</h3>
          <p>{summary?.overview || "Run summarization to generate an exam-focused overview."}</p>
          <ul>{(summary?.key_points || []).map((point) => <li key={point}>{point}</li>)}</ul>
        </article>
        <article className="side-panel">
          <h3>Key terms</h3>
          <div className="chips">
            {(summary?.terms || ["Upload", "Summarize", "Revise"]).map((term) => <span key={term}>{term}</span>)}
          </div>
          <p className="metric">{summary ? `${summary.estimated_read_minutes} min read` : "Ready for AI generation"}</p>
        </article>
      </section>
    );
  }

  if (activeTab === "flashcards") {
    return <CardsGrid items={flashcards} />;
  }

  if (activeTab === "quiz") {
    return <QuizList questions={quiz} />;
  }

  if (activeTab === "roadmap") {
    return <Roadmap tasks={roadmap} />;
  }

  if (activeTab === "tutor") {
    return <TutorPanel answer={tutorAnswer} voice={voiceExplanation} busy={busy} onAsk={onAskTutor} />;
  }

  return <Difficulty difficulty={difficulty} />;
}

function EmptyState() {
  return (
    <section className="empty">
      <Play size={28} />
      <h3>Start with a lecture PDF or slide deck</h3>
      <p>After upload, generate summaries, quizzes, flashcards, a revision roadmap, and difficulty analysis from the same source.</p>
    </section>
  );
}

function CardsGrid({ items }) {
  const [flipped, setFlipped] = useState({});

  if (!items.length) return <Placeholder title="Flashcards" copy="Generate flashcards to drill definitions and exam prompts." />;
  return (
    <section className="card-grid">
      {items.map((card, index) => (
        <article className={flipped[card.id] ? "study-card flipped" : "study-card"} key={card.id || `${card.front}-${index}`}>
          <div className="card-meta">
            <span>{card.difficulty}</span>
            <span>{card.concept || `Card ${index + 1}`}</span>
          </div>
          <h3>{flipped[card.id] ? "Answer" : card.front}</h3>
          <p>{flipped[card.id] ? card.back : "Think through the answer, then flip the card to check recall."}</p>
          <div className="tag-row">
            {(card.tags || []).map((tag) => <small key={tag}>{tag}</small>)}
          </div>
          <button className="secondary-button" onClick={() => setFlipped((current) => ({ ...current, [card.id]: !current[card.id] }))}>
            <RotateCcw size={16} />
            <span>{flipped[card.id] ? "Show prompt" : "Flip card"}</span>
          </button>
        </article>
      ))}
    </section>
  );
}

function QuizList({ questions }) {
  const [answers, setAnswers] = useState({});

  if (!questions.length) return <Placeholder title="Quiz" copy="Generate a quiz to test recall from the uploaded material." />;
  const answeredCount = Object.keys(answers).length;
  const correctCount = questions.filter((question) => answers[question.id] === question.answer).length;

  return (
    <section className="quiz-list">
      <div className="quiz-summary">
        <strong>{correctCount}/{questions.length} correct</strong>
        <span>{answeredCount ? `${Math.round((correctCount / answeredCount) * 100)}% on answered questions` : "Choose answers to start scoring"}</span>
        <button className="icon-button" onClick={() => setAnswers({})} aria-label="Reset quiz">
          <RotateCcw size={16} />
        </button>
      </div>
      {questions.map((question, index) => (
        <article className="quiz-item" key={question.id || `${question.prompt}-${index}`}>
          <div className="card-meta">
            <span>Question {index + 1}</span>
            <span>{question.difficulty}</span>
            <span>{question.concept}</span>
          </div>
          <h3>{question.prompt}</h3>
          <div className="choices">
            {question.choices.map((choice) => {
              const selected = answers[question.id] === choice;
              const isCorrect = choice === question.answer;
              const wasAnswered = Boolean(answers[question.id]);
              return (
                <button
                  className={choiceClassName({ selected, isCorrect, wasAnswered })}
                  key={choice}
                  onClick={() => setAnswers((current) => ({ ...current, [question.id]: choice }))}
                >
                  <span>{choice}</span>
                  {wasAnswered && isCorrect ? <CheckCircle2 size={16} /> : null}
                  {selected && !isCorrect ? <XCircle size={16} /> : null}
                </button>
              );
            })}
          </div>
          {answers[question.id] ? (
            <div className="answer-note">
              <strong>{answers[question.id] === question.answer ? "Correct" : `Answer: ${question.answer}`}</strong>
              <p>{question.explanation}</p>
            </div>
          ) : null}
        </article>
      ))}
    </section>
  );
}

function Roadmap({ tasks }) {
  if (!tasks.length) return <Placeholder title="Study roadmap" copy="Generate a plan after choosing the exam date." />;
  return (
    <section className="timeline">
      {tasks.map((task) => (
        <article className="timeline-item" key={task.day}>
          <span>Day {task.day}</span>
          <h3>{task.focus}</h3>
          <p>{task.date} • {task.duration_minutes} minutes</p>
          <ul>{task.tasks.map((item) => <li key={item}>{item}</li>)}</ul>
        </article>
      ))}
    </section>
  );
}

function Difficulty({ difficulty }) {
  if (!difficulty) return <Placeholder title="Difficulty analysis" copy="Analyze the material to estimate study intensity and strategy." />;
  return (
    <section className="content-grid">
      <article className="primary-panel">
        <h3>{difficulty.level} difficulty</h3>
        <div className="score-bar"><span style={{ width: `${difficulty.score}%` }} /></div>
        <p>{difficulty.recommended_strategy}</p>
      </article>
      <article className="side-panel">
        <h3>Signals</h3>
        <ul>{difficulty.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>
      </article>
    </section>
  );
}

function TutorPanel({ answer, voice, busy, onAsk }) {
  const [question, setQuestion] = useState("");

  function submitQuestion(event) {
    event.preventDefault();
    if (!question.trim()) return;
    onAsk(question.trim());
  }

  return (
    <section className="content-grid">
      <article className="primary-panel tutor-panel">
        <h3>AI tutor</h3>
        <form className="tutor-form" onSubmit={submitQuestion}>
          <input
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask about a concept from the uploaded material"
          />
          <button disabled={busy || !question.trim()}>
            {busy ? <Loader2 className="spin" size={16} /> : <Send size={16} />}
            <span>Ask</span>
          </button>
        </form>
        {answer ? (
          <div className="tutor-answer">
            <strong>{answer.question}</strong>
            <p>{answer.answer}</p>
            <div className="chips">
              {answer.cited_concepts.map((concept) => <span key={concept}>{concept}</span>)}
            </div>
          </div>
        ) : (
          <p>Ask a question after uploading material to get a focused exam explanation.</p>
        )}
      </article>
      <article className="side-panel">
        <h3>Voice explanation</h3>
        <p>{voice?.script || "Generate a voice explanation to listen to a quick revision script."}</p>
        {voice ? <p className="metric">{voice.estimated_seconds}s script</p> : null}
        {answer?.follow_up_questions?.length ? (
          <div className="follow-ups">
            {answer.follow_up_questions.map((item) => (
              <button key={item} onClick={() => setQuestion(item)}>{item}</button>
            ))}
          </div>
        ) : null}
      </article>
    </section>
  );
}

function Placeholder({ title, copy }) {
  return (
    <section className="placeholder">
      <h3>{title}</h3>
      <p>{copy}</p>
    </section>
  );
}

async function post(path) {
  const response = await fetch(`${API_BASE}${path}`, { method: "POST" });
  return parseResponse(response);
}

async function postJson(path, body) {
  const response = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body)
  });
  return parseResponse(response);
}

async function parseResponse(response) {
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.detail || "Request failed");
  }
  return payload;
}

function getDefaultExamDate() {
  const date = new Date();
  date.setDate(date.getDate() + 14);
  return date.toISOString().slice(0, 10);
}

function choiceClassName({ selected, isCorrect, wasAnswered }) {
  if (!wasAnswered) return "";
  if (isCorrect) return "correct";
  if (selected) return "incorrect";
  return "muted";
}

function speak(text, language) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = language === "arabic" ? "ar" : "en-US";
  utterance.rate = 0.95;
  window.speechSynthesis.speak(utterance);
}

createRoot(document.getElementById("root")).render(<App />);
