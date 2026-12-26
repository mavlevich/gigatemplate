"""Logging to stderr: text for people or JSON for machines."""

import logging
import sys
import traceback
from collections.abc import Iterator
from typing import TYPE_CHECKING, Literal

import structlog

if TYPE_CHECKING:
    from structlog.typing import EventDict, ExcInfo, Processor, WrappedLogger


def describe_error(error: BaseException) -> str:
    """Return a traceback without messages, source code and variables, which can hold a secret."""
    return "\n".join(_describe(error, set()))


def _describe(error: BaseException, seen: set[int]) -> Iterator[str]:
    if id(error) in seen:
        return
    seen.add(id(error))
    cause = error.__cause__ or (None if error.__suppress_context__ else error.__context__)
    if cause:
        yield from _describe(cause, seen)
    if isinstance(error, BaseExceptionGroup):
        for part in error.exceptions:
            yield from _describe(part, seen)
    yield type(error).__name__
    for frame, line in traceback.walk_tb(error.__traceback__):
        yield f"  {frame.f_code.co_filename}:{line} in {frame.f_code.co_qualname}"
    if isinstance(error, SyntaxError):
        yield f"  {error.filename}:{error.lineno}"


def _describe_exc_info(exc_info: ExcInfo) -> str:
    return describe_error(exc_info[1])


_render_exc_info = structlog.processors.ExceptionRenderer(_describe_exc_info)


def hide_error_text(logger: WrappedLogger, method: str, event: EventDict) -> EventDict:
    """Describe every error in a log line. No other code turns an error into text."""
    event = _render_exc_info(logger, method, event)
    for name, value in event.items():
        if isinstance(value, BaseException):
            event[name] = type(value).__name__
    return event


def shared_processors(log_format: Literal["console", "json"]) -> list[Processor]:
    renderer = (
        structlog.processors.JSONRenderer()
        if log_format == "json"
        else structlog.dev.ConsoleRenderer(colors=sys.stderr.isatty())
    )
    return [
        structlog.contextvars.merge_contextvars,
        hide_error_text,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        renderer,
    ]


def configure_logging(level: str, log_format: Literal["console", "json"]) -> None:
    structlog.configure(
        processors=shared_processors(log_format),
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelNamesMapping()[level.upper()]
        ),
        logger_factory=structlog.WriteLoggerFactory(file=sys.stderr),
        cache_logger_on_first_use=False,
    )
