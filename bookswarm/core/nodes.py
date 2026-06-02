import asyncio
import logging

from bookswarm.config.settings import settings
from bookswarm.core.state import BookState

logger = logging.getLogger(__name__)

MAX_RETRY = 3

_progress_hook: object = None


def set_progress_hook(hook: object) -> None:
    global _progress_hook
    _progress_hook = hook


def _push(event: dict) -> None:
    if _progress_hook is not None:
        try:
            _progress_hook(event)  # type: ignore
        except Exception:
            pass


# ── Tier 1: Orchestration ───────────────────────────────────────────────────

def orchestrate_node(state: BookState) -> BookState:
    # OrchestratorAgent runs pre-graph to build outline.
    # This node initializes defaults for downstream nodes.
    book_id = state.get("book_id", "unknown")
    logger.info("orchestrate_node: initializing", extra={"book_id": book_id})
    _push({"event": "phase", "phase": "orchestrating", "message": "Building outline..."})
    state["status"] = "outlining"
    if "outline" not in state:
        state["outline"] = []
    if "drafts" not in state:
        state["drafts"] = {}
    if "critic_results" not in state:
        state["critic_results"] = {}
    if "retry_counts" not in state:
        state["retry_counts"] = {}
    if "lore_state" not in state:
        state["lore_state"] = {}
    if "style_guide" not in state:
        state["style_guide"] = {}
    return state


async def outline_node(state: BookState) -> BookState:
    from bookswarm.agents.plot_outline import PlotOutlineAgent

    outline = state.get("outline", [])
    if not outline:
        return state

    agent = PlotOutlineAgent.from_settings()
    book_title = state.get("title", "")
    genre = state.get("genre", "fiction")
    style_desc = state.get("style_guide", {}).get("description", "")

    async def _expand_one(ch: dict) -> dict:
        plan = await agent.expand_chapter(
            ch,
            book_title=book_title,
            genre=genre,
            style_description=style_desc,
        )
        merged = dict(ch)
        merged["scene_plan"] = plan
        return merged

    tasks = [_expand_one(ch) for ch in outline]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    enriched = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            enriched.append(outline[i])
        else:
            enriched.append(result)
            ch = enriched[-1]
            sp = ch.get("scene_plan")
            scenes_list = []
            if sp is not None and hasattr(sp, "scenes"):
                scenes_list = [s.model_dump() if hasattr(s, "model_dump") else s for s in sp.scenes]
            _push({"event": "chapter_plan", "chapter_num": ch.get("chapter_num", i+1),
                   "title": ch.get("title", ""), "scenes": scenes_list})
    state["outline"] = enriched
    return state


# ── Tier 2: Parallel Workers ────────────────────────────────────────────────

async def draft_parallel_node(state: BookState) -> BookState:
    from bookswarm.agents.chapter_writer import ChapterWriterAgent
    from bookswarm.agents.schemas import ChapterScenePlan

    state["status"] = "drafting"
    outline = state.get("outline", [])
    if not outline:
        return state

    _push({"event": "phase", "phase": "drafting", "message": "Writing chapters in parallel..."})

    agent = ChapterWriterAgent.from_settings()
    semaphore = asyncio.Semaphore(settings.max_parallel_workers)

    async def draft_one(ch: dict):
        async with semaphore:
            scene_plan = ch.get("scene_plan")
            if scene_plan is None:
                return None
            if isinstance(scene_plan, dict):
                scene_plan = ChapterScenePlan.model_validate(scene_plan)

            n = ch.get("chapter_num", 0)
            return await agent.draft_chapter(
                chapter_plan=scene_plan,
                character_snapshots=state.get("lore_state", {}).get("characters", []),
                open_threads=state.get("lore_state", {}).get("open_threads", []),
                style_guide=state.get("style_guide", {}),
                prev_chapter_summary=_get_prev_summary(n, state),
                genre=state.get("genre", "fiction"),
                agent_id=n,
            )

    tasks = []
    for ch in outline:
        n = ch.get("chapter_num", 0)
        existing = state.get("drafts", {}).get(n)
        if existing is not None and existing.status == "approved":
            continue
        tasks.append(draft_one(ch))

    results = await asyncio.gather(*tasks, return_exceptions=True)
    success_count = 0
    error_count = 0
    for result in results:
        if isinstance(result, Exception) or result is None:
            error_count += 1
            continue
        state.setdefault("drafts", {})[result.chapter_num] = result
        success_count += 1
        preview = result.content[:200] + "..." if len(result.content) > 200 else result.content
        _push({"event": "chapter_draft", "chapter_num": result.chapter_num,
               "title": result.title, "word_count": result.word_count,
               "content_preview": preview})
    logger.info(
        "draft_parallel_node: completed",
        extra={"chapter_count": len(tasks), "success": success_count, "errors": error_count},
    )
    return state


def _get_prev_summary(chapter_num: int, state: BookState) -> str:
    if chapter_num <= 1:
        return ""
    prev_draft = state.get("drafts", {}).get(chapter_num - 1)
    if prev_draft is None:
        return ""
    words = prev_draft.content.split()
    if len(words) <= 500:
        return prev_draft.content
    return " ".join(words[:500])


async def specialist_node(state: BookState) -> BookState:
    from bookswarm.agents.specialists import (
        DialogueRefiner,
        PacingAgent,
        SensoryLayer,
    )

    drafts = state.get("drafts", {})
    if not drafts:
        return state

    _push({"event": "phase", "phase": "specialists", "message": "Refining prose..."})

    genre = state.get("genre", "fiction")
    style_guide = state.get("style_guide", {})

    if genre == "fiction":
        specialist_classes = [DialogueRefiner, SensoryLayer, PacingAgent]
    else:
        specialist_classes = [PacingAgent]

    specialists = [cls.from_settings() for cls in specialist_classes]
    semaphore = asyncio.Semaphore(settings.max_parallel_workers)

    async def refine_one(ch_num: int, draft):
        async with semaphore:
            for specialist in specialists:
                draft = await specialist.refine(draft, style_guide)
            return ch_num, draft

    tasks = [
        refine_one(n, d)
        for n, d in drafts.items()
        if d.status != "approved"
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    for result in results:
        if isinstance(result, Exception) or result is None:
            continue
        ch_num, refined = result
        state["drafts"][ch_num] = refined
        _push({"event": "specialist_done", "chapter_num": ch_num})
    return state


# ── Tier 3: Critics ─────────────────────────────────────────────────────────

async def critique_node(state: BookState) -> BookState:
    from bookswarm.agents.critics import ContinuityChecker, FactChecker, ToneAlignment
    from bookswarm.core.state import CriticResult

    state["status"] = "reviewing"
    drafts = state.get("drafts", {})
    if not drafts:
        return state

    genre = state.get("genre", "fiction")
    style_guide = state.get("style_guide", {})

    _push({"event": "phase", "phase": "critique", "message": "Evaluating chapters..."})

    tone = ToneAlignment.from_settings()
    continuity = ContinuityChecker.from_settings()
    fact = FactChecker.from_settings() if genre == "nonfiction" else None

    semaphore = asyncio.Semaphore(settings.max_parallel_workers)

    async def evaluate_one(ch_num: int, draft):
        async with semaphore:
            results: list[CriticResult] = []
            results.append(await tone.evaluate(draft, style_guide))
            results.append(await continuity.evaluate(draft, style_guide))
            if fact is not None:
                results.append(await fact.evaluate(draft, style_guide))

            all_pass = all(r.pass_ for r in results)
            avg_score = sum(r.score for r in results) // len(results)
            all_issues = [i for r in results for i in r.issues]
            all_corrections = [c for r in results for c in r.corrections]

            return ch_num, CriticResult(
                pass_=all_pass,
                score=avg_score,
                issues=all_issues,
                corrections=all_corrections,
            )

    tasks = [
        evaluate_one(n, d)
        for n, d in drafts.items()
        if d.status != "approved"
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    pass_count = 0
    fail_count = 0
    for result in results:
        if isinstance(result, Exception) or result is None:
            continue
        ch_num, verdict = result
        state.setdefault("critic_results", {})[ch_num] = verdict
        _push({"event": "critic_done", "chapter_num": ch_num,
               "pass": verdict.pass_, "score": verdict.score,
               "issues": verdict.issues, "corrections": verdict.corrections})
        if verdict.pass_:
            pass_count += 1
        else:
            fail_count += 1
    logger.info(
        "critique_node: completed",
        extra={"pass": pass_count, "fail": fail_count},
    )
    return state


# ── Assembly ────────────────────────────────────────────────────────────────

async def pyramid_merge_node(state: BookState) -> BookState:
    from bookswarm.agents.merge import PyramidMergeAgent

    drafts = state.get("drafts", {})
    if not drafts:
        return state

    approved = [d for d in drafts.values() if d.status == "approved"]
    if not approved:
        return state

    agent = PyramidMergeAgent.from_settings()
    state["merged_content"] = await agent.pyramid_merge(approved)
    return state


def export_node(state: BookState) -> BookState:
    from bookswarm.output.docx_export import export_docx
    from bookswarm.output.review import generate_review_summary

    drafts = list(state.get("drafts", {}).values())
    metadata = {
        "title": state.get("title", "Untitled"),
        "genre": state.get("genre", "fiction"),
        "style_guide": state.get("style_guide", {}),
    }

    if drafts:
        state["docx_bytes"] = export_docx(drafts, metadata)
        try:
            from bookswarm.output.pdf_export import drafts_to_html, export_pdf
            html = drafts_to_html(drafts, metadata)
            state["pdf_bytes"] = export_pdf(html)
        except OSError:
            pass  # WeasyPrint unavailable on this system

    flagged = state.get("human_review_flagged", [])
    if flagged:
        state["review_summary"] = generate_review_summary(
            flagged, state.get("drafts", {})
        )

    state["status"] = "done"
    docx_size = len(state.get("docx_bytes", b""))
    _push({"event": "complete", "docx_size": docx_size, "chapters": len(drafts)})
    logger.info(
        "export_node: done",
        extra={"docx_bytes": docx_size, "flagged": len(flagged)},
    )
    return state


# ── Conditional Router ──────────────────────────────────────────────────────

def flag_for_human_review(chapter_num: int, state: BookState) -> None:
    flagged = state.setdefault("human_review_flagged", [])
    flagged.append(chapter_num)  # type: ignore[attr-defined]


def route_critique(state: BookState) -> str:
    for ch_num, result in state.get("critic_results", {}).items():
        if not result.pass_:
            retries = state.get("retry_counts", {}).get(ch_num, 0)
            if retries < MAX_RETRY:
                state.setdefault("retry_counts", {})[ch_num] = retries + 1
                return "retry"
            flag_for_human_review(ch_num, state)
    return "pass"
