"""Формирование отчётов для студента и преподавателя."""
from __future__ import annotations

import json
from typing import Any

from questions import ZONE_LABELS

# Фиксированные суммы заданий по зонам (фонетика — динамическая)
TOTALS = {
    "rod": 6,
    "padezhi": 4,
    "vid": 4,
    "syntax": 3,
    "leksika": 3,
}


def _recommendations(d: dict[str, Any]) -> list[str]:
    """Персонализированные рекомендации (зоны роста)."""
    tips: list[str] = []
    if d.get("fonetika_errors", 0) > 2:
        tips.append("🗣️ Тренируйте различие твёрдых и мягких согласных "
                    "(мать/мат, быть/быт, угол/уголь) и редукцию гласных (молоко, корова).")
    if d.get("grammar_rod_errors", 0) > 2:
        tips.append("📚 Запомните род: мой (он), моя (она), моё (оно).")
    if d.get("grammar_padezhi_errors", 0) > 2:
        tips.append("🧭 Обратите внимание на предлоги и падежи: живу В + предложный падеж "
                    "(в Туркменистане), иду В + винительный (в школу).")
    if d.get("grammar_vid_errors", 0) > 2:
        tips.append("⏳ Повторите вид глагола: совершенный (сделал, напишу) и "
                    "несовершенный (делаю, смотрю).")
    if d.get("syntax_errors", 0) > 1:
        tips.append("📝 Порядок слов в русском: КТО + ДЕЛАЕТ + ЧТО (Я читаю книгу).")
    if d.get("leksika_errors", 0) > 1:
        tips.append("📖 Будьте осторожны со словами, которые звучат похоже, "
                    "но имеют разное значение.")
    return tips


def format_student_results(d: dict[str, Any]) -> str:
    """Текст результатов для студента."""
    ft = d.get("fonetika_total", 0)
    lines = [
        "✅ <b>Диагностика завершена!</b>",
        "",
        "📊 <b>Ваши результаты:</b>",
        "",
        f"• Фонетика: <b>{d.get('fonetika_errors', 0)} / {ft}</b> ошибок",
        f"• Род существительных: <b>{d.get('grammar_rod_errors', 0)} / {TOTALS['rod']}</b>",
        f"• Падежи и предлоги: <b>{d.get('grammar_padezhi_errors', 0)} / {TOTALS['padezhi']}</b>",
        f"• Вид глагола: <b>{d.get('grammar_vid_errors', 0)} / {TOTALS['vid']}</b>",
        f"• Синтаксис (порядок слов): <b>{d.get('syntax_errors', 0)} / {TOTALS['syntax']}</b>",
        f"• Лексика: <b>{d.get('leksika_errors', 0)} / {TOTALS['leksika']}</b>",
    ]

    tips = _recommendations(d)
    if tips:
        lines += ["", "🔍 <b>Ваши зоны роста:</b>", ""]
        lines += [f"{t}" for t in tips]
    else:
        lines += ["", "🎉 Отличный результат! Серьёзных зон роста не выявлено."]

    lines += [
        "",
        "Преподаватель получил полный отчёт. "
        "Вы можете пройти диагностику ещё раз или перейти к тренировочным упражнениям.",
    ]
    return "\n".join(lines)


def format_teacher_report(row: dict[str, Any]) -> str:
    """Подробный отчёт для преподавателя по записи из БД."""
    ft = row.get("fonetika_total", 0)
    username = row.get("username") or "—"
    lines = [
        f"👤 <b>Отчёт по студенту</b> (сессия #{row.get('id')})",
        "",
        f"• ID: <code>{row.get('user_id')}</code>",
        f"• Username: @{username}" if username != "—" else "• Username: —",
        f"• Уровень: <b>{row.get('level')}</b>",
        f"• Дата: {row.get('session_date')}",
        "",
        "📊 <b>Ошибки по зонам:</b>",
        f"• Фонетика: {row.get('fonetika_errors', 0)} / {ft}",
        f"• Род существительных: {row.get('grammar_rod_errors', 0)} / {TOTALS['rod']}",
        f"• Падежи и предлоги: {row.get('grammar_padezhi_errors', 0)} / {TOTALS['padezhi']}",
        f"• Вид глагола: {row.get('grammar_vid_errors', 0)} / {TOTALS['vid']}",
        f"• Синтаксис: {row.get('syntax_errors', 0)} / {TOTALS['syntax']}",
        f"• Лексика: {row.get('leksika_errors', 0)} / {TOTALS['leksika']}",
    ]

    voice = row.get("voice_file_link")
    if voice:
        lines += ["", f"🎙️ Голосовая запись: <code>{voice}</code>"]

    # Подробный лог ответов
    log = row.get("detailed_log")
    if isinstance(log, str):
        try:
            log = json.loads(log)
        except (json.JSONDecodeError, TypeError):
            log = []
    if log:
        lines += ["", "📋 <b>Подробный лог ответов:</b>"]
        for i, item in enumerate(log, 1):
            mark = "❌" if item.get("is_error") else "✅"
            zone = ZONE_LABELS.get(item.get("zone", ""), item.get("zone", ""))
            ua = item.get("user_answer", "")
            lines.append(f"{i}. {mark} [{zone}] ответ: «{ua}»")

    return "\n".join(lines)
