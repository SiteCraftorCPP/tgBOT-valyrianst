"""Админ-панель преподавателя: /admin."""
from __future__ import annotations

import csv
import io
import json
import os
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, FSInputFile, Message

import keyboards as kb
from config import get_settings
from database import (
    clear_db,
    get_all_sessions,
    get_sessions_by_user,
    get_stats,
    get_users_with_voices,
)
from reports import format_teacher_report
from states import AdminState

router = Router()
settings = get_settings()


def _is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids_list


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer("⛔ У вас нет доступа к этой команде.")
        return
    await state.clear()
    await message.answer(
        f"👨‍🏫 <b>Панель преподавателя</b>\n\nВаш ID: <code>{message.from_user.id}</code>",
        reply_markup=kb.admin_keyboard(),
    )


@router.callback_query(F.data == "admin:menu")
async def admin_menu(callback: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return
    await state.clear()
    await callback.answer()
    await callback.message.answer(
        "👨‍🏫 <b>Панель преподавателя</b>", reply_markup=kb.admin_keyboard()
    )


@router.callback_query(F.data == "admin:stats")
async def admin_stats(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return
    await callback.answer()
    stats = await get_stats()
    by_level = stats.get("by_level", {})
    levels_txt = "\n".join(f"  • {lvl}: {cnt}" for lvl, cnt in by_level.items()) or "  —"
    text = (
        "📊 <b>Статистика</b>\n\n"
        f"• Всего сессий: <b>{stats.get('total_sessions', 0)}</b>\n"
        f"• Уникальных студентов: <b>{stats.get('total_users', 0)}</b>\n"
        f"• Голосовых записей: <b>{stats.get('total_voices', 0)}</b>\n\n"
        f"<b>По уровням:</b>\n{levels_txt}"
    )
    await callback.message.answer(text, reply_markup=kb.admin_back_keyboard())


@router.callback_query(F.data == "admin:student")
async def admin_student_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return
    await callback.answer()
    await state.set_state(AdminState.waiting_student_id)
    await callback.message.answer(
        "👤 Отправьте <b>ID студента</b> (числом), чтобы получить отчёт по его сессиям.",
        reply_markup=kb.admin_back_keyboard(),
    )


@router.message(AdminState.waiting_student_id, F.text)
async def admin_student_report(message: Message, state: FSMContext) -> None:
    if not _is_admin(message.from_user.id):
        return
    raw = message.text.strip()
    if not raw.isdigit():
        await message.answer("⚠️ Введите корректный числовой ID студента.")
        return

    user_id = int(raw)
    sessions = await get_sessions_by_user(user_id)
    await state.clear()

    if not sessions:
        await message.answer(
            f"По студенту <code>{user_id}</code> сессий не найдено.",
            reply_markup=kb.admin_back_keyboard(),
        )
        return

    await message.answer(
        f"Найдено сессий: <b>{len(sessions)}</b>. Показываю последние 5:"
    )
    for row in sessions[:5]:
        await message.answer(format_teacher_report(row))
        voice = row.get("voice_file_link")
        if voice and os.path.exists(voice):
            try:
                await message.answer_voice(
                    FSInputFile(voice),
                    caption=f"🎙️ Запись (сессия #{row['id']})",
                )
            except Exception:  # noqa: BLE001
                pass
    await message.answer("Готово.", reply_markup=kb.admin_back_keyboard())


@router.callback_query(F.data == "admin:voices")
async def admin_voices(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return
    await callback.answer()
    voices = await get_users_with_voices()
    if not voices:
        await callback.message.answer(
            "🎙️ Голосовых записей пока нет.", reply_markup=kb.admin_back_keyboard()
        )
        return
    await callback.message.answer(
        f"🎙️ <b>Голосовые записи</b> (всего {len(voices)}):",
        reply_markup=kb.voices_list_keyboard(voices),
    )


@router.callback_query(F.data.startswith("admin:voice:"))
async def admin_voice_get(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return
    await callback.answer()
    session_id = int(callback.data.split(":")[-1])
    sessions = await get_all_sessions()
    row = next((s for s in sessions if s["id"] == session_id), None)
    if not row or not row.get("voice_file_link"):
        await callback.message.answer("Запись не найдена.")
        return
    path = row["voice_file_link"]
    if os.path.exists(path):
        await callback.message.answer_voice(
            FSInputFile(path),
            caption=f"🎙️ Студент {row.get('username') or row['user_id']} · сессия #{session_id}",
        )
    else:
        await callback.message.answer(
            f"Файл не найден на диске: <code>{path}</code>"
        )


@router.callback_query(F.data == "admin:export_csv")
async def admin_export_csv(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return
    await callback.answer("Готовлю CSV…")
    rows = await get_all_sessions()
    if not rows:
        await callback.message.answer("База пуста.", reply_markup=kb.admin_back_keyboard())
        return

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    data = buf.getvalue().encode("utf-8-sig")

    fname = f"diagnostics_{datetime.now():%Y%m%d_%H%M%S}.csv"
    await callback.message.answer_document(
        BufferedInputFile(data, filename=fname),
        caption=f"📥 Экспорт: {len(rows)} сессий",
        reply_markup=kb.admin_back_keyboard(),
    )


@router.callback_query(F.data == "admin:export_json")
async def admin_export_json(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return
    await callback.answer("Готовлю JSON…")
    rows = await get_all_sessions()
    if not rows:
        await callback.message.answer("База пуста.", reply_markup=kb.admin_back_keyboard())
        return

    for r in rows:
        if isinstance(r.get("detailed_log"), str):
            try:
                r["detailed_log"] = json.loads(r["detailed_log"])
            except (json.JSONDecodeError, TypeError):
                pass

    data = json.dumps(rows, ensure_ascii=False, indent=2).encode("utf-8")
    fname = f"diagnostics_{datetime.now():%Y%m%d_%H%M%S}.json"
    await callback.message.answer_document(
        BufferedInputFile(data, filename=fname),
        caption=f"📥 Экспорт: {len(rows)} сессий",
        reply_markup=kb.admin_back_keyboard(),
    )


@router.callback_query(F.data == "admin:clear")
async def admin_clear_confirm(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return
    await callback.answer()
    await callback.message.answer(
        "⚠️ <b>Вы уверены?</b>\n\nБудут удалены ВСЕ сессии из базы. "
        "Это действие необратимо.",
        reply_markup=kb.admin_clear_confirm_keyboard(),
    )


@router.callback_query(F.data == "admin:clear_yes")
async def admin_clear_do(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return
    count = await clear_db()
    await callback.answer("База очищена")
    await callback.message.answer(
        f"🗑️ Удалено сессий: <b>{count}</b>.",
        reply_markup=kb.admin_back_keyboard(),
    )
