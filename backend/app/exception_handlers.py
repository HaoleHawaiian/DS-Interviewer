from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError, OperationalError


async def database_unavailable_handler(_request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "Database is unavailable. Start Postgres with "
                "`docker compose up -d postgres`, then run "
                "`cd backend && alembic upgrade head`."
            ),
            "error": str(getattr(exc, "orig", exc)),
        },
    )


def register_exception_handlers(app) -> None:
    app.add_exception_handler(OperationalError, database_unavailable_handler)
    app.add_exception_handler(DBAPIError, database_unavailable_handler)

    async def connection_refused_handler(_request: Request, exc: ConnectionRefusedError) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={
                "detail": (
                    "Could not connect to Postgres on localhost:5432. "
                    "Start Docker Desktop, then run `docker compose up -d postgres`."
                ),
                "error": str(exc),
            },
        )

    app.add_exception_handler(ConnectionRefusedError, connection_refused_handler)
