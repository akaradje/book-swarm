from celery import Celery

from bookswarm.config.settings import settings

celery_app = Celery(
    "bookswarm",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_acks_late=True,
    task_retry_backoff=True,
    task_max_retries=3,
    task_default_retry_delay=10,
    worker_prefetch_multiplier=1,
    task_track_started=True,
)


@celery_app.task(name="bookswarm.generate_book")
def generate_book_task(book_id: str) -> dict:
    return {"status": "queued", "book_id": book_id}


@celery_app.task(name="bookswarm.draft_chapter")
def draft_chapter_task(book_id: str, chapter_num: int) -> dict:
    return {
        "status": "queued",
        "book_id": book_id,
        "chapter_num": chapter_num,
    }
