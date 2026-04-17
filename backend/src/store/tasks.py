from typing import Dict, Any
from uuid import uuid4
from datetime import datetime

# In-memory store (in produzione useresti Redis/DB)
tasks: Dict[str, Dict[str, Any]] = {}
sessions: Dict[str, Dict[str, Any]] = {}


def create_task() -> str:
    task_id = str(uuid4())
    tasks[task_id] = {
        "id": task_id,
        "status": "pending",
        "progress": 0,
        "current_step": "",
        "result": None,
        "error": None,
        "created_at": datetime.now().isoformat()
    }
    return task_id


def update_task(task_id: str, **kwargs):
    if task_id in tasks:
        tasks[task_id].update(kwargs)


def get_task(task_id: str) -> Dict[str, Any] | None:
    return tasks.get(task_id)


def create_session(task_id: str, files: Dict, analysis: Dict) -> str:
    session_id = str(uuid4())
    sessions[session_id] = {
        "id": session_id,
        "task_id": task_id,
        "files": files,
        "analysis": analysis,
        "chat_history": [],
        "created_at": datetime.now().isoformat()
    }
    return session_id


def get_session(session_id: str) -> Dict[str, Any] | None:
    return sessions.get(session_id)


def add_message(session_id: str, role: str, content: str):
    if session_id in sessions:
        sessions[session_id]["chat_history"].append({
            "role": role,
            "content": content
        })