"""One format for all errors: application/problem+json from RFC 9457."""

import http.client
from collections.abc import Callable, Coroutine, Iterator, Mapping
from functools import lru_cache
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse, Response

MEDIA_TYPE = "application/problem+json"


class Problem(BaseModel):
    """Body of an error response."""

    title: str
    status: int
    request_id: str
    detail: str | None = None
    errors: list[dict[str, str]] | None = None


def problem_response(problem: Problem, headers: Mapping[str, str] | None = None) -> JSONResponse:
    return JSONResponse(
        problem.model_dump(exclude_none=True), problem.status, headers, media_type=MEDIA_TYPE
    )


def make_problem(
    request_id: str,
    status: int,
    detail: str | None = None,
    errors: list[dict[str, str]] | None = None,
) -> Problem:
    title = http.client.responses.get(status, "Error")
    return Problem(
        title=title,
        status=status,
        request_id=request_id,
        detail=None if detail == title else detail,
        errors=errors,
    )


async def _http_error(request: Request, error: HTTPException) -> Response:
    """The detail of an HTTPException is written for the client."""
    if error.status_code < 200 or error.status_code in {204, 304}:
        return Response(status_code=error.status_code, headers=error.headers)
    detail = error.detail if isinstance(error.detail, str) else None
    problem = make_problem(request.scope["request_id"], error.status_code, detail)
    return problem_response(problem, error.headers)


def _find_names(schema: dict[str, Any] | list[Any]) -> Iterator[str]:
    if isinstance(schema, dict):
        if isinstance(schema.get("properties"), dict):
            yield from schema["properties"]
        if "in" in schema and isinstance(schema.get("name"), str):
            yield schema["name"]
    for part in schema.values() if isinstance(schema, dict) else schema:
        if isinstance(part, dict | list):
            yield from _find_names(part)


@lru_cache(maxsize=1)
def _declared_names(app: FastAPI) -> frozenset[str]:
    """Names of fields and parameters in the OpenAPI schema, which are not secret."""
    return frozenset(_find_names(app.openapi()))


async def _invalid_request(request: Request, error: RequestValidationError) -> Response:
    """Name the fields and the broken rules. Values and messages can hold a secret.

    So can keys that the client has invented. Each of them becomes "*".
    """
    known = _declared_names(request.app) | {"body", "cookie", "header", "path", "query"}
    found = [
        (
            ".".join(
                str(part) if isinstance(part, int) or part in known else "*" for part in item["loc"]
            ),
            item["type"],
        )
        for item in error.errors()
    ]
    # Invented keys become equal, and the same error twice tells nothing new.
    errors = [{"location": location, "code": code} for location, code in dict.fromkeys(found)]
    return problem_response(make_problem(request.scope["request_id"], 422, errors=errors))


type ErrorHandler = Callable[[Request, Any], Coroutine[Any, Any, Response]]

ERROR_HANDLERS: dict[int | type[Exception], ErrorHandler] = {
    HTTPException: _http_error,
    RequestValidationError: _invalid_request,
}
