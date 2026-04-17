from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Any
import asyncio

from ..store.tasks import create_task, update_task, get_task, create_session
from ..services.agent import analyze_codebase

router = APIRouter()


class AnalyzeRequest(BaseModel):
    files: Dict[str, Any]


class TaskResponse(BaseModel):
    task_id: str


@router.post("/analyze", response_model=TaskResponse)
async def start_analysis(request: AnalyzeRequest, background_tasks: BackgroundTasks):
    """Avvia l'analisi del codebase"""
    task_id = create_task()

    # Lancia analisi in background
    background_tasks.add_task(run_analysis, task_id, request.files)

    return {"task_id": task_id}


@router.get("/analyze/{task_id}")
async def get_analysis_status(task_id: str):
    task = get_task(task_id)
    if not task:
        return {"error": "Task not found"}, 404
    return task


async def run_analysis(task_id: str, files: Dict):
    try:
        update_task(task_id, status="running", current_step="starting")

        async def on_progress(step: str, progress: int):
            update_task(task_id, current_step=step, progress=progress)

        analysis = await analyze_codebase(files, task_id, on_progress)

        session_id = create_session(task_id, files, analysis)

        update_task(
            task_id,
            status="complete",
            progress=100,
            current_step="done",
            result={
                "analysis": analysis,
                "session_id": session_id
            }
        )

    except Exception as e:
        update_task(
            task_id,
            status="error",
            error=str(e)
        )