from sqlalchemy import text

from app.database import engine


async def check_database_connection() -> tuple[bool, str | None]:
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        return True, None
    except Exception as exc:
        return False, str(getattr(exc, "orig", exc))
