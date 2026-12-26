"""Runs the application with Granian. No other file knows about the server."""

import logging
import re
import sys
import threading
from typing import TYPE_CHECKING, Any, Literal

import structlog
from granian import Granian
from granian.constants import Interfaces

from .logs import configure_logging, shared_processors
from .settings import Settings, load_settings

if TYPE_CHECKING:
    from fastapi import FastAPI
    from structlog.typing import EventDict, WrappedLogger

log = structlog.get_logger()


def make_app(settings: Settings) -> FastAPI:
    """Create the application. If this fails, log the error without its text and exit."""
    try:
        # Imported here, because an error in a module of the application is caught too.
        from .api import create_app

        return create_app(settings)
    except Exception as error:
        log.critical("application not created", exc_info=error)
    raise SystemExit(1)


def load_app() -> FastAPI:
    """Create the application in the worker process, which starts without any state."""
    settings = load_settings(Settings)
    configure_logging(settings.log_level, settings.log_format)
    # Python prints these errors with their text, unless told otherwise.
    threading.excepthook = lambda failed: log.error("thread failed", exc_info=failed.exc_value)
    sys.unraisablehook = lambda failed: log.error("error ignored", exc_info=failed.exc_value)
    logging.raiseExceptions = False
    return make_app(settings)


# Messages of other packages that are shown, by the logger that writes them. They hold only
# numbers and the address from our own settings.
_SAFE_MESSAGES = {
    "_granian": re.compile(
        r"""Starting\ granian\ \(main\ PID:\ \d+\)
        | Listening\ at:\ https?://[\w.:\[\]-]+
        | Spawning\ worker-\d+\ with\ PID:\ \d+
        | (Started|Stopping|Stopped|Stopping\ old|Stopped\ old|Respawning)\ worker-\d+
        | Unexpected\ exit\ from\ worker-\d+
        | Killing\ (old\ )?worker-\d+\ after\ it\ refused\ to\ gracefully\ stop
        | Worker\ crash\ loop\ detected,\ exiting
        | Changes\ detected,\ reloading\ workers\.\.
        | Shutting\ down\ granian
        | Granian\ shutdown\ completed,\ see\ ya!
        | ASGI\ lifespan\ startup\ failed
        | Application\ callable\ raised\ an\ exception""",
        re.VERBOSE | re.ASCII,
    ),
    "asyncio": re.compile(
        r"Task exception was never retrieved|Task was destroyed but it is pending!"
    ),
}


def _hide_text(_logger: WrappedLogger, _method: str, event: EventDict) -> EventDict:
    """Hide what other packages write to the log, because it can hold a secret.

    The place in the code shows which message it was. Some packages add a traceback to their
    text, so of a safe message only the first line is kept.
    """
    record: logging.LogRecord = event["_record"]
    event["logger"] = record.name
    event["event"] = str(event["event"]).partition("\n")[0]
    safe = _SAFE_MESSAGES.get(record.name.partition(".")[0])
    if not (safe and safe.fullmatch(event["event"])):
        event["event"] = "message of another package"
        event["source"] = f"{record.pathname}:{record.lineno}"
    return event


def _log_config(level: str, log_format: Literal["console", "json"]) -> dict[str, Any]:
    """Send the standard library logs of the server and of other packages to our format."""
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "shared": {
                "()": structlog.stdlib.ProcessorFormatter,
                "processors": [
                    _hide_text,
                    structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                    *shared_processors(log_format),
                ],
            }
        },
        "handlers": {"stderr": {"class": "logging.StreamHandler", "formatter": "shared"}},
        # Granian adds its own handlers unless its loggers are listed.
        "loggers": {"_granian": {"handlers": [], "level": level.upper()}, "granian.access": {}},
        "root": {"handlers": ["stderr"], "level": level.upper()},
    }


def serve(*, reload: bool = False, target: str = f"{__name__}:{load_app.__name__}") -> None:
    settings = load_settings(Settings)
    Granian(
        target,
        factory=True,
        address=settings.host,
        port=settings.port,
        interface=Interfaces.ASGI,
        log_dictconfig=_log_config(settings.log_level, settings.log_format),
        # Without a limit a stuck request would block the shutdown forever.
        workers_kill_timeout=settings.shutdown_timeout,
        reload=reload,
        # A syntax error must not stop the development server.
        reload_ignore_worker_failure=reload,
    ).serve()
