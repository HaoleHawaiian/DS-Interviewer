from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine
from app.exception_handlers import register_exception_handlers
from app.health import check_database_connection
from app.routers import admin, interview, meta


@asynccontextmanager
async def lifespan(app: FastAPI):
    db_ok, db_error = await check_database_connection()
    if db_ok:
        print("Database connection OK")
    else:
        print(f"WARNING: Database unavailable — {db_error}")
    yield
    await engine.dispose()


app = FastAPI(title="DS-Interviewer API", lifespan=lifespan)
register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(meta.router)
app.include_router(admin.router)
app.include_router(interview.router)


@app.get("/health")
async def health():
    db_ok, db_error = await check_database_connection()
    payload = {
        "status": "ok" if db_ok else "degraded",
        "database": "ok" if db_ok else "unavailable",
    }
    if db_error:
        payload["database_error"] = db_error
    return payload
