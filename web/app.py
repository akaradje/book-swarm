import asyncio
import uuid
from io import BytesIO
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from web import progress as pg

app = FastAPI(title="Book Swarm")

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/generate")
async def generate(
    title: str = Form(...),
    genre: str = Form("fiction"),
    word_count: int = Form(15000),
    num_chapters: int = Form(5),
    style_description: str = Form(""),
):
    book_id = uuid.uuid4().hex[:12]
    asyncio.create_task(_run_generation(book_id, title, genre, word_count, num_chapters, style_description))
    return {"book_id": book_id, "status": "started"}


@app.get("/api/progress/{book_id}")
async def progress_stream(book_id: str):
    q = pg.create_stream(book_id)

    async def event_stream():
        while True:
            data = await q.get()
            if data is None:
                break
            yield f"data: {data}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.get("/api/download/{book_id}/docx")
async def download_docx(book_id: str):
    result = pg.get_result(book_id)
    if not result or "docx_bytes" not in result:
        return {"error": "not found or still generating"}
    return StreamingResponse(
        BytesIO(result["docx_bytes"]),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={book_id}.docx"},
    )


@app.get("/api/download/{book_id}/pdf")
async def download_pdf(book_id: str):
    result = pg.get_result(book_id)
    if not result or "pdf_bytes" not in result:
        return {"error": "not found or still generating"}
    return StreamingResponse(
        BytesIO(result["pdf_bytes"]),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={book_id}.pdf"},
    )


async def _run_generation(
    book_id: str,
    title: str,
    genre: str,
    word_count: int,
    num_chapters: int,
    style_description: str,
) -> None:
    try:
        from bookswarm.agents.orchestrator import OrchestratorAgent
        from bookswarm.core import nodes
        from bookswarm.core.graph import build_graph
        from bookswarm.core.state import BookState

        nodes.set_progress_hook(lambda e: pg.push(book_id, e))

        orchestrator = OrchestratorAgent.from_settings()
        outline = await orchestrator.build_outline(
            title=title,
            genre=genre,
            word_count=word_count,
            num_chapters=num_chapters,
            style_description=style_description,
        )

        pg.push(book_id, {
            "event": "outline_done",
            "chapters": len(outline.chapters),
            "titles": [ch.title for ch in outline.chapters],
        })

        initial: BookState = {  # type: ignore[typeddict-item]
            "book_id": book_id,
            "title": title,
            "genre": genre,
            "style_guide": {"description": style_description},
            "outline": [ch.model_dump() for ch in outline.chapters],
            "drafts": {},
            "lore_state": {},
            "critic_results": {},
            "retry_counts": {},
            "status": "outlining",
        }

        graph = build_graph()
        result = await graph.ainvoke(initial)

        pg.store_result(book_id, dict(result))

    except Exception as exc:
        pg.push(book_id, {"event": "error", "message": str(exc)})
    finally:
        nodes.set_progress_hook(None)
        pg.close_stream(book_id)
