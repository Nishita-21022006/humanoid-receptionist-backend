import os
import secrets
from collections import deque
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()

DEVICE_TOKEN = os.getenv("DEVICE_TOKEN", "")
INSTRUCTOR_TOKEN = os.getenv("INSTRUCTOR_TOKEN", "")

app = FastAPI(
    title="Humanoid Receptionist API",
    description="Cloud API for student questions, instructor replies, and ESP32 status.",
    version="1.0.0",
)

# The dashboard will be hosted separately during the next stage.
# Authentication is still required for all data-changing/API routes.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"],
)

# Prototype storage: data is held in memory and is cleared when the service restarts.
questions = deque(maxlen=200)
replies = deque(maxlen=200)
device_state = {"mode": "idle", "led": "blue", "servo_action": "neutral"}


def check_token(provided: str | None, expected: str, role: str):
    if not expected:
        raise HTTPException(status_code=503, detail=f"{role} token is not configured")
    if not provided or not secrets.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Invalid API key")


def require_device(x_api_key: str | None = Header(default=None, alias="X-API-Key")):
    check_token(x_api_key, DEVICE_TOKEN, "Device")


def require_instructor(x_api_key: str | None = Header(default=None, alias="X-API-Key")):
    check_token(x_api_key, INSTRUCTOR_TOKEN, "Instructor")


class QuestionIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class ReplyIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class DeviceStateIn(BaseModel):
    mode: Literal["idle", "listening", "waiting", "speaking", "error"] = "idle"
    led: Literal["red", "green", "blue", "off"] = "blue"
    servo_action: Literal["neutral", "look_left", "look_right", "nod", "wave"] = "neutral"


@app.get("/")
def home():
    return {"service": "Humanoid Receptionist API", "status": "running", "docs": "/docs"}


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/questions", dependencies=[Depends(require_device)])
def submit_question(payload: QuestionIn):
    item = {
        "id": str(uuid4()),
        "text": payload.text.strip(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "waiting",
    }
    if not item["text"]:
        raise HTTPException(status_code=422, detail="Question cannot be blank")
    questions.append(item)
    return {"ok": True, "question": item}


@app.get("/api/questions", dependencies=[Depends(require_instructor)])
def get_questions():
    return {"questions": list(questions)}


@app.post("/api/questions/{question_id}/reply", dependencies=[Depends(require_instructor)])
def submit_reply(question_id: str, payload: ReplyIn):
    matching = next((q for q in questions if q["id"] == question_id), None)
    if matching is None:
        raise HTTPException(status_code=404, detail="Question not found")
    reply = {
        "id": str(uuid4()),
        "question_id": question_id,
        "text": payload.text.strip(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    if not reply["text"]:
        raise HTTPException(status_code=422, detail="Reply cannot be blank")
    matching["status"] = "answered"
    replies.append(reply)
    return {"ok": True, "reply": reply}


@app.get("/api/replies/next", dependencies=[Depends(require_device)])
def get_next_reply():
    if not replies:
        return {"reply": None}
    return {"reply": replies.popleft()}


@app.get("/api/device/state", dependencies=[Depends(require_device)])
def get_device_state():
    return device_state


@app.post("/api/device/state", dependencies=[Depends(require_instructor)])
def set_device_state(payload: DeviceStateIn):
    device_state.update(payload.model_dump())
    return {"ok": True, "device_state": device_state}
