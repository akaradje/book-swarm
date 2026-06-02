import asyncio
import json
from typing import Optional

_progress_queues: dict[str, asyncio.Queue[Optional[str]]] = {}
_task_results: dict[str, dict] = {}


def create_stream(book_id: str) -> asyncio.Queue[Optional[str]]:
    q: asyncio.Queue[Optional[str]] = asyncio.Queue()
    _progress_queues[book_id] = q
    return q


def push(book_id: str, event: dict) -> None:
    q = _progress_queues.get(book_id)
    if q:
        try:
            q.put_nowait(json.dumps(event))
        except asyncio.QueueFull:
            pass


def close_stream(book_id: str) -> None:
    q = _progress_queues.get(book_id)
    if q:
        q.put_nowait(None)  # signal EOF
        del _progress_queues[book_id]


def store_result(book_id: str, result: dict) -> None:
    _task_results[book_id] = result


def get_result(book_id: str) -> Optional[dict]:
    return _task_results.get(book_id)
