"""FSM-состояния бота."""
from aiogram.fsm.state import State, StatesGroup


class Diagnostic(StatesGroup):
    """Состояния прохождения диагностики."""

    choosing_level = State()   # выбор уровня A1/A2/B1
    in_progress = State()      # отвечает на вопросы с инлайн-кнопками
    waiting_text = State()     # ждём текстовый ответ (перестановка слов)
    waiting_voice = State()    # ждём голосовое сообщение
    finished = State()         # диагностика завершена, доступны результаты/тренировки


class AdminState(StatesGroup):
    """Состояния админ-панели."""

    waiting_student_id = State()   # ввод user_id студента для отчёта
