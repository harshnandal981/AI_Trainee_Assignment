from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import Lock
from typing import Dict, List, Optional
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


app = FastAPI(title="AI Trainee Assessment Backend", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://ai-trainee-assignment-frontend.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class StartTaskRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


class ReplyRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    answer: str = Field(..., min_length=1, max_length=1000)


class ConversationItem(BaseModel):
    role: str
    text: str
    timestamp: str


class StartTaskResponse(BaseModel):
    session_id: str
    frontend_message: str
    backend_message: str
    question: str
    question_index: int
    total_questions: int
    conversation: List[ConversationItem]
    final_output: Optional[str] = None


class ReplyResponse(BaseModel):
    session_id: str
    frontend_message: str
    backend_message: Optional[str] = None
    question: Optional[str] = None
    question_index: int
    total_questions: int
    conversation: List[ConversationItem]
    final_output: Optional[str] = None
    completed: bool = False


@dataclass
class ConversationState:
    session_id: str
    original_request: str
    questions: List[str]
    answers: List[str] = field(default_factory=list)
    conversation: List[ConversationItem] = field(default_factory=list)
    final_output: Optional[str] = None
    completed: bool = False


conversation_store: Dict[str, ConversationState] = {}
store_lock = Lock()


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_request(message: str) -> str:
    return " ".join(message.strip().split())


def build_questions(user_request: str) -> List[str]:
    request = user_request.lower()

    if any(keyword in request for keyword in ["blog", "article", "post", "write"]):
        return [
            "What format should I create? (blog/article/post/press release/newsletter/essay)",
            "What tone should the blog use? (formal/casual/friendly/persuasive)",
            "What length do you want? (short/medium/long)",
            "Who is the target audience? (general readers/recruiters/executives/students)",
        ]

    if any(keyword in request for keyword in ["summary", "summarize", "report"]):
        return [
            "What format should I create? (summary/report/briefing)",
            "What style should I use? (concise/detailed/executive)",
            "What length do you want? (short/medium/long)",
            "Who will read the result? (general readers/recruiters/executives/students)",
        ]

    return [
        "What format should I create? (blog/article/post/press release/newsletter/essay)",
        "What tone should I use? (formal/casual/friendly/persuasive)",
        "What length do you want? (short/medium/long)",
        "Who is the target audience? (general readers/recruiters/executives/students)",
    ]


def pick_answer(answers: List[str], index: int, fallback: str) -> str:
    if index < len(answers):
        return answers[index].strip() or fallback
    return fallback


def detect_format(request: str, answers: List[str]) -> str:
    known_formats = {
        "blog",
        "article",
        "post",
        "press release",
        "newsletter",
        "essay",
        "summary",
        "report",
        "briefing",
    }

    for answer in answers:
        candidate = answer.strip().lower()
        if candidate in known_formats:
            return candidate

    request_lower = request.lower()
    if "press release" in request_lower:
        return "press release"
    if "newsletter" in request_lower:
        return "newsletter"
    if "essay" in request_lower:
        return "essay"
    if any(keyword in request_lower for keyword in ["summary", "summarize", "report", "briefing"]):
        return "summary"
    if "post" in request_lower:
        return "post"
    if "article" in request_lower:
        return "article"
    if "blog" in request_lower or "write" in request_lower:
        return "blog"
    return "article"


def detect_tone(answers: List[str]) -> str:
    known_tones = {"formal", "casual", "friendly", "persuasive", "concise", "detailed", "executive"}
    for answer in answers:
        candidate = answer.strip().lower()
        if candidate in known_tones:
            return candidate
    return "friendly"


def detect_length(answers: List[str]) -> str:
    known_lengths = {"short", "medium", "long"}
    for answer in answers:
        candidate = answer.strip().lower()
        if candidate in known_lengths:
            return candidate
    return "medium"


def detect_audience(answers: List[str]) -> str:
    known_audiences = {
        "general readers",
        "recruiters",
        "executives",
        "students",
        "small businesses",
        "business owners",
    }
    for answer in answers:
        candidate = answer.strip().lower()
        if candidate in known_audiences:
            return candidate
    return "general readers"


def extract_topic(request: str) -> str:
    lowered_request = request.lower()
    markers = [
        " on ",
        " about ",
        " for ",
        " regarding ",
        " on the topic of ",
    ]

    for marker in markers:
        if marker in lowered_request:
            topic = request.split(marker, 1)[1].strip()
            if topic:
                return topic.rstrip(".")

    return request.rstrip(".")


def build_article_body(topic: str, tone: str, audience: str, length: str, format_name: str) -> str:
    format_label = format_name.title()

    if length == "short":
        return (
            f"This {format_name} gives a concise look at {topic}. Written in a {tone} tone for {audience}, it highlights the key idea, why it matters, and one practical takeaway."
        )

    if length == "long":
        return (
            f"This {format_name} explores {topic} in more depth. Written in a {tone} tone for {audience}, it explains the background, current impact, and practical implications. "
            f"It also includes a clear view of opportunities, risks, and the next steps readers should consider."
        )

    return (
        f"This {format_name} introduces {topic} in a balanced, easy-to-read way. Written in a {tone} tone for {audience}, it covers the main point, a few supporting details, and a helpful takeaway."
    )


def build_format_output(format_name: str, topic: str, tone: str, audience: str, length: str) -> str:
    if format_name == "press release":
        headline = f"FOR IMMEDIATE RELEASE: {topic.title()}"
        body = build_article_body(topic, tone, audience, length, format_name)
        return (
            f"{headline}\n\n"
            f"{body}\n\n"
            "Contact: Communications Team\n"
            "About: This release was generated by the backend agent after collecting the user's clarification answers."
        )

    if format_name == "newsletter":
        headline = f"Newsletter Update: {topic.title()}"
        body = build_article_body(topic, tone, audience, length, format_name)
        return (
            f"{headline}\n\n"
            f"Hello readers,\n\n{body}\n\n"
            "What to watch next: teams should keep the topic practical, readable, and tied to the audience's goals."
        )

    if format_name == "essay":
        headline = f"Essay: {topic.title()}"
        body = build_article_body(topic, tone, audience, length, format_name)
        return (
            f"{headline}\n\n"
            f"Introduction: {body}\n\n"
            "Conclusion: The topic deserves careful attention because the best outcomes come from combining clear thinking with real-world application."
        )

    if format_name in {"summary", "report", "briefing"}:
        headline = f"{format_name.title()}: {topic.title()}"
        body = build_article_body(topic, tone, audience, length, format_name)
        return (
            f"{headline}\n\n"
            f"Key Points:\n- {body}\n- The backend agent kept the response aligned to the requested audience.\n- The output can be reused as a demo-ready recruiter sample."
        )

    headline = f"{format_label_from_type(format_name)}: {topic.title()}"
    body = build_article_body(topic, tone, audience, length, format_name)
    return f"{headline}\n\n{body}\n\nClosing Thought: A strong {format_name} stays focused, readable, and specific to the audience's needs."


def format_label_from_type(format_name: str) -> str:
    if format_name == "post":
        return "Social Post"
    return format_name.title()


def build_final_output(state: ConversationState) -> str:
    request = state.original_request
    format_name = detect_format(request, state.answers)
    tone = detect_tone(state.answers)
    length = detect_length(state.answers)
    audience = detect_audience(state.answers)
    topic = extract_topic(request)

    request_lower = request.lower()
    if format_name in {"blog", "article", "post", "press release", "newsletter", "essay", "summary", "report", "briefing"}:
        return build_format_output(format_name, topic, tone, audience, length)

    if any(keyword in request_lower for keyword in ["summary", "summarize", "report"]):
        return build_format_output("summary", topic, tone, audience, length)

    fallback_format = "article"
    return build_format_output(fallback_format, topic, tone, audience, length)


def build_conversation_item(role: str, text: str) -> ConversationItem:
    return ConversationItem(role=role, text=text, timestamp=timestamp())


def get_state(session_id: str) -> ConversationState:
    with store_lock:
        state = conversation_store.get(session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Conversation session not found")
    return state


@app.get("/")
def health_check() -> dict:
    return {"status": "ok", "message": "AI Trainee Assessment backend is running"}


@app.post("/start-task", response_model=StartTaskResponse)
def start_task(payload: StartTaskRequest) -> StartTaskResponse:
    user_request = normalize_request(payload.message)
    session_id = str(uuid4())
    questions = build_questions(user_request)
    state = ConversationState(session_id=session_id, original_request=user_request, questions=questions)

    frontend_message = "Frontend Agent: I received your request and I am sending it to the backend agent for clarification."
    backend_message = f"Backend Agent: Thanks. I need a few details before I generate the final output."

    state.conversation.extend(
        [
            build_conversation_item("frontend", frontend_message),
            build_conversation_item("backend", backend_message),
            build_conversation_item("backend", questions[0]),
        ]
    )

    with store_lock:
        conversation_store[session_id] = state

    return StartTaskResponse(
        session_id=session_id,
        frontend_message=frontend_message,
        backend_message=backend_message,
        question=questions[0],
        question_index=0,
        total_questions=len(questions),
        conversation=state.conversation,
    )


@app.post("/reply", response_model=ReplyResponse)
def reply_to_task(payload: ReplyRequest) -> ReplyResponse:
    state = get_state(payload.session_id)

    if state.completed:
        return ReplyResponse(
            session_id=state.session_id,
            frontend_message="Frontend Agent: This conversation is already complete.",
            question=None,
            question_index=len(state.questions),
            total_questions=len(state.questions),
            conversation=state.conversation,
            final_output=state.final_output,
            completed=True,
        )

    answer = normalize_request(payload.answer)
    current_index = len(state.answers)
    state.answers.append(answer)
    state.conversation.append(build_conversation_item("user", answer))

    frontend_message = f"Frontend Agent: I captured the answer and forwarded it to the backend agent."

    if current_index + 1 < len(state.questions):
        next_question = state.questions[current_index + 1]
        backend_message = f"Backend Agent: Thanks. I still need one more detail."
        state.conversation.extend(
            [
                build_conversation_item("frontend", frontend_message),
                build_conversation_item("backend", backend_message),
                build_conversation_item("backend", next_question),
            ]
        )

        return ReplyResponse(
            session_id=state.session_id,
            frontend_message=frontend_message,
            backend_message=backend_message,
            question=next_question,
            question_index=current_index + 1,
            total_questions=len(state.questions),
            conversation=state.conversation,
        )

    final_output = build_final_output(state)
    state.final_output = final_output
    state.completed = True

    backend_message = "Backend Agent: I have enough details. Here is the final result."
    state.conversation.extend(
        [
            build_conversation_item("frontend", frontend_message),
            build_conversation_item("backend", backend_message),
            build_conversation_item("backend", final_output),
        ]
    )

    return ReplyResponse(
        session_id=state.session_id,
        frontend_message=frontend_message,
        backend_message=backend_message,
        question=None,
        question_index=len(state.questions),
        total_questions=len(state.questions),
        conversation=state.conversation,
        final_output=final_output,
        completed=True,
    )
