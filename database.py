"""Слой работы с базой данных (SQLite через aiosqlite).

Хранит результаты диагностических сессий согласно ТЗ.
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import aiosqlite

from config import get_settings

settings = get_settings()

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id                 INTEGER NOT NULL,
    username                TEXT,
    level                   TEXT,
    session_date            TEXT,
    fonetika_errors         INTEGER DEFAULT 0,
    fonetika_total          INTEGER DEFAULT 0,
    grammar_rod_errors      INTEGER DEFAULT 0,
    grammar_padezhi_errors  INTEGER DEFAULT 0,
    grammar_vid_errors      INTEGER DEFAULT 0,
    syntax_errors           INTEGER DEFAULT 0,
    leksika_errors          INTEGER DEFAULT 0,
    voice_file_link         TEXT,
    detailed_log            TEXT
);
"""


async def init_db() -> None:
    """Создать таблицы, если их ещё нет."""
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        await db.execute(_SCHEMA)
        await db.commit()


async def save_session(data: dict[str, Any]) -> int:
    """Сохранить результат сессии. Возвращает id новой записи."""
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        cursor = await db.execute(
            """
            INSERT INTO sessions (
                user_id, username, level, session_date,
                fonetika_errors, fonetika_total,
                grammar_rod_errors, grammar_padezhi_errors, grammar_vid_errors,
                syntax_errors, leksika_errors,
                voice_file_link, detailed_log
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["user_id"],
                data.get("username"),
                data.get("level"),
                data.get("session_date", datetime.now().isoformat(timespec="seconds")),
                data.get("fonetika_errors", 0),
                data.get("fonetika_total", 0),
                data.get("grammar_rod_errors", 0),
                data.get("grammar_padezhi_errors", 0),
                data.get("grammar_vid_errors", 0),
                data.get("syntax_errors", 0),
                data.get("leksika_errors", 0),
                data.get("voice_file_link"),
                json.dumps(data.get("detailed_log", []), ensure_ascii=False),
            ),
        )
        await db.commit()
        return cursor.lastrowid


async def update_voice_link(session_id: int, voice_link: str) -> None:
    """Привязать ссылку на голосовое сообщение к сессии."""
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        await db.execute(
            "UPDATE sessions SET voice_file_link = ? WHERE id = ?",
            (voice_link, session_id),
        )
        await db.commit()


async def get_sessions_by_user(user_id: int) -> list[dict]:
    """Все сессии конкретного студента (новые сверху)."""
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM sessions WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_latest_session(user_id: int) -> dict | None:
    """Последняя сессия студента."""
    sessions = await get_sessions_by_user(user_id)
    return sessions[0] if sessions else None


async def get_all_sessions() -> list[dict]:
    """Все сессии (для экспорта)."""
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM sessions ORDER BY id DESC")
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_stats() -> dict[str, Any]:
    """Сводная статистика для админ-панели."""
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT
                COUNT(*)                       AS total_sessions,
                COUNT(DISTINCT user_id)        AS total_users,
                COUNT(voice_file_link)         AS total_voices
            FROM sessions
            """
        )
        row = await cur.fetchone()
        stats = dict(row) if row else {}

        cur = await db.execute(
            "SELECT level, COUNT(*) AS cnt FROM sessions GROUP BY level"
        )
        by_level = {r["level"] or "—": r["cnt"] for r in await cur.fetchall()}
        stats["by_level"] = by_level
        return stats


async def clear_db() -> int:
    """Очистить таблицу сессий. Возвращает число удалённых строк."""
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM sessions")
        (count,) = await cur.fetchone()
        await db.execute("DELETE FROM sessions")
        await db.commit()
        return count


async def get_users_with_voices() -> list[dict]:
    """Список сессий, где есть сохранённое голосовое сообщение."""
    async with aiosqlite.connect(settings.DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT id, user_id, username, level, session_date, voice_file_link "
            "FROM sessions WHERE voice_file_link IS NOT NULL AND voice_file_link != '' "
            "ORDER BY id DESC"
        )
        return [dict(r) for r in await cursor.fetchall()]
