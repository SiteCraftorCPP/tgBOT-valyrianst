"""Инлайн-клавиатуры бота."""
from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def level_keyboard() -> InlineKeyboardMarkup:
    """Выбор уровня владения языком."""
    kb = InlineKeyboardBuilder()
    kb.button(text="🟢 A1 — Начальный", callback_data="level:A1")
    kb.button(text="🟡 A2 — Базовый", callback_data="level:A2")
    kb.button(text="🔵 B1 — Средний", callback_data="level:B1")
    kb.adjust(1)
    return kb.as_markup()


def options_keyboard(options: list[dict]) -> InlineKeyboardMarkup:
    """Клавиатура с вариантами ответа для текущего задания.

    callback_data = "ans:<index>"
    """
    kb = InlineKeyboardBuilder()
    for idx, opt in enumerate(options):
        kb.button(text=opt["text"], callback_data=f"ans:{idx}")
    kb.adjust(1)
    return kb.as_markup()


def skip_voice_keyboard() -> InlineKeyboardMarkup:
    """Кнопка пропуска голосового задания."""
    kb = InlineKeyboardBuilder()
    kb.button(text="⏭️ Пропустить запись голоса", callback_data="skip_voice")
    kb.adjust(1)
    return kb.as_markup()


def results_keyboard() -> InlineKeyboardMarkup:
    """Действия после завершения диагностики."""
    kb = InlineKeyboardBuilder()
    kb.button(text="🔄 Пройти диагностику заново", callback_data="restart")
    kb.button(text="🏋️ Тренировочные упражнения", callback_data="training")
    kb.adjust(1)
    return kb.as_markup()


def training_keyboard() -> InlineKeyboardMarkup:
    """Меню тренировочных упражнений."""
    kb = InlineKeyboardBuilder()
    kb.button(text="🗣️ Твёрдые / мягкие согласные", callback_data="train:soft")
    kb.button(text="📚 Род существительных", callback_data="train:rod")
    kb.button(text="🧭 Падежи и предлоги", callback_data="train:padezhi")
    kb.button(text="📝 Порядок слов", callback_data="train:syntax")
    kb.button(text="🔙 Назад к результатам", callback_data="train:back")
    kb.adjust(1)
    return kb.as_markup()


def back_to_training_keyboard() -> InlineKeyboardMarkup:
    """Возврат в меню тренировок."""
    kb = InlineKeyboardBuilder()
    kb.button(text="🔙 К списку упражнений", callback_data="training")
    kb.button(text="🔄 Новая диагностика", callback_data="restart")
    kb.adjust(1)
    return kb.as_markup()


# --------------------------------------------------------------------------- #
#  Админ-панель                                                                #
# --------------------------------------------------------------------------- #

def admin_keyboard() -> InlineKeyboardMarkup:
    """Главное меню преподавателя."""
    kb = InlineKeyboardBuilder()
    kb.button(text="📊 Статистика", callback_data="admin:stats")
    kb.button(text="👤 Отчёт по студенту", callback_data="admin:student")
    kb.button(text="🎙️ Голосовые записи", callback_data="admin:voices")
    kb.button(text="📥 Экспорт базы (CSV)", callback_data="admin:export_csv")
    kb.button(text="📥 Экспорт базы (JSON)", callback_data="admin:export_json")
    kb.button(text="🗑️ Очистить базу", callback_data="admin:clear")
    kb.adjust(1)
    return kb.as_markup()


def admin_back_keyboard() -> InlineKeyboardMarkup:
    """Кнопка возврата в админ-меню."""
    kb = InlineKeyboardBuilder()
    kb.button(text="🔙 В меню преподавателя", callback_data="admin:menu")
    kb.adjust(1)
    return kb.as_markup()


def admin_clear_confirm_keyboard() -> InlineKeyboardMarkup:
    """Подтверждение очистки базы."""
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Да, очистить всё", callback_data="admin:clear_yes")
    kb.button(text="❌ Отмена", callback_data="admin:menu")
    kb.adjust(1)
    return kb.as_markup()


def voices_list_keyboard(voices: list[dict]) -> InlineKeyboardMarkup:
    """Список голосовых записей (кнопка на каждую сессию)."""
    kb = InlineKeyboardBuilder()
    for v in voices[:20]:
        name = v.get("username") or v.get("user_id")
        kb.button(
            text=f"🎧 {name} · {v.get('level', '')} · #{v['id']}",
            callback_data=f"admin:voice:{v['id']}",
        )
    kb.button(text="🔙 В меню преподавателя", callback_data="admin:menu")
    kb.adjust(1)
    return kb.as_markup()
