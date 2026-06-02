import json
import logging
import sys
from datetime import datetime, timezone
from typing import Optional


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "book_id"):
            payload["book_id"] = record.book_id
        if hasattr(record, "chapter_num"):
            payload["chapter_num"] = record.chapter_num
        if record.exc_info and record.exc_info[1]:
            payload["error"] = str(record.exc_info[1])
        return json.dumps(payload)


class BookLogAdapter(logging.LoggerAdapter):
    def __init__(
        self,
        logger: logging.Logger,
        book_id: Optional[str] = None,
        chapter_num: Optional[int] = None,
    ) -> None:
        super().__init__(logger, {})
        self.book_id = book_id
        self.chapter_num = chapter_num

    def process(self, msg, kwargs):
        kwargs["extra"] = kwargs.get("extra", {})
        if self.book_id:
            kwargs["extra"]["book_id"] = self.book_id
        if self.chapter_num is not None:
            kwargs["extra"]["chapter_num"] = self.chapter_num
        return msg, kwargs


def setup_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JSONFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))


def get_logger(
    name: str,
    book_id: Optional[str] = None,
    chapter_num: Optional[int] = None,
) -> BookLogAdapter:
    logger = logging.getLogger(name)
    return BookLogAdapter(logger, book_id=book_id, chapter_num=chapter_num)
