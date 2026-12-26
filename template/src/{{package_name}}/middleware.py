"""Request ID, time limit, last resort for errors and one log line for every request."""

import asyncio
import time
import uuid
from typing import TYPE_CHECKING

import structlog
from starlette.datastructures import MutableHeaders

from .errors import make_problem, problem_response

if TYPE_CHECKING:
    from starlette.types import ASGIApp, Message, Receive, Scope, Send

log = structlog.get_logger()


class ResponseAbortedError(Exception):
    """The response has started, so the only way to report an error is to cut it off."""


class RequestMiddleware:
    def __init__(self, app: ASGIApp, request_timeout: float) -> None:
        self.app = app
        self.request_timeout = request_timeout

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        # An ID from the client is not trusted: it could be forged or repeated.
        request_id = str(uuid.uuid7())
        scope["request_id"] = request_id
        structlog.contextvars.clear_contextvars()
        with structlog.contextvars.bound_contextvars(request_id=request_id):
            await self._handle(scope, receive, send)

    async def _handle(self, scope: Scope, receive: Receive, send: Send) -> None:
        started = time.perf_counter()
        status: int | None = None
        finished = False
        failure: int | None = None
        limit = asyncio.timeout(self.request_timeout)

        async def send_with_id(message: Message) -> None:
            nonlocal status, finished
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = scope["request_id"]
            await send(message)
            if message["type"] == "http.response.body":
                finished = not message.get("more_body", False)

        async def send_in_time(message: Message) -> None:
            # A handler can catch the cancellation and still try to answer.
            if limit.expired():
                raise TimeoutError
            await send_with_id(message)

        try:
            try:
                async with limit:
                    await self.app(scope, receive, send_in_time)
            except Exception as error:
                if not limit.expired():
                    failure = 500
                    log.error("request failed", exc_info=error)
            if limit.expired():
                failure = 503
                log.warning("request timed out", seconds=self.request_timeout)
            if failure and status is None:
                problem = make_problem(scope["request_id"], failure)
                await problem_response(problem)(scope, receive, send_with_id)
        finally:
            # Also when the server cancels the request. The path and the query can hold a
            # secret, so the log has only the route.
            log.info(
                "request",
                method=scope["method"],
                route=getattr(scope.get("route"), "path", None),
                status=status,
                aborted=not finished,
                milliseconds=round((time.perf_counter() - started) * 1000),
            )
        # A client that has left is not an error of the server.
        if failure and not finished:
            raise ResponseAbortedError
