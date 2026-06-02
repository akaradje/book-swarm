LORE_CACHE_TTL = 3600  # 1 hour, per blueprint 3.2


def progress_key(book_id: str) -> str:
    return f"book:{book_id}:progress"


def draft_key(book_id: str, chapter_num: int) -> str:
    return f"book:{book_id}:ch:{chapter_num}:draft"


def lore_cache_key(book_id: str) -> str:
    return f"book:{book_id}:lore_cache"


def style_guide_key(book_id: str) -> str:
    return f"book:{book_id}:style_guide"
