import logging

from bookswarm.config.settings import settings

_sentry_available = False

logger = logging.getLogger(__name__)


def init_sentry() -> None:
    global _sentry_available
    dsn = settings.sentry_dsn
    if not dsn:
        logger.debug("Sentry DSN not set — skipping")
        return
    try:
        import sentry_sdk  # type: ignore[import-untyped]
        sentry_sdk.init(
            dsn=dsn,
            traces_sample_rate=0.1,
            environment="production",
        )
        _sentry_available = True
        logger.info("Sentry initialized")
    except ImportError:
        logger.debug("sentry-sdk not installed — skipping")


def capture_exception(exc: Exception) -> None:
    if not _sentry_available:
        return
    try:
        import sentry_sdk
        sentry_sdk.capture_exception(exc)
    except Exception:
        pass
