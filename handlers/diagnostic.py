"""Основной поток диагностики: приветствие, вопросы, результаты, тренировки."""
from __future__ import annotations

import os
import re
import logging
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

import keyboards as kb
from config import get_settings
from database import get_latest_session, save_session
from questions import build_session
from reports import format_student_results, format_teacher_report
from states import Diagnostic

router = Router()
settings = get_settings()
logger = logging.getLogger("diagnostic_bot")

WELCOME_TEXT = (
    "🇷🇺 <b>Здравствуйте!</b>\n\n"
    "Это диагностический бот для выявления ошибок в русской речи "
    "у туркменоязычных студентов.\n\n"
    "Бот проверит ваши знания в нескольких областях:\n"
    "• Произношение (фонетика)\n"
    "• Грамматика (род, падежи, глаголы)\n"
    "• Порядок слов в предложении\n"
    "• Слова и выражения (лексика)\n\n"
    "Выберите ваш уровень владения русским языком:"
)


# --------------------------------------------------------------------------- #
#  Вспомогательное                                                            #
# --------------------------------------------------------------------------- #

def _normalize(text: str) -> str:
    """Нормализация текста для сравнения (перестановка слов)."""
    text = text.lower().strip().replace("ё", "е")
    text = re.sub(r"[^\w\s]", "", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text)
    return text


def _init_counters() -> dict:
    zones = ["fonetika", "rod", "padezhi", "vid", "syntax", "leksika"]
    return {z: 0 for z in zones}


async def _start_session(
    message: Message, state: FSMContext, level: str, username: str | None = None
) -> None:
    """Инициализировать сессию для уровня и задать первый вопрос."""
    questions = build_session(level)
    await state.set_data({
        "level": level,
        "username": username,
        "questions": questions,
        "index": 0,
        "errors": _init_counters(),
        "totals": _init_counters(),
        "log": [],
        "voice_link": None,
    })
    await _send_question(message, state)


async def _send_question(message: Message, state: FSMContext) -> None:
    """Отправить текущий вопрос или завершить диагностику."""
    data = await state.get_data()
    questions = data["questions"]
    index = data["index"]

    if index >= len(questions):
        await _finish(message, state)
        return

    q = questions[index]
    progress = f"<i>Вопрос {index + 1} из {len(questions)}</i>\n\n"
    qtype = q["type"]

    if qtype == "audio":
        await state.set_state(Diagnostic.in_progress)
        audio_path = os.path.join(settings.AUDIO_DIR, q["audio"])
        caption = progress + q["prompt"]
        if os.path.exists(audio_path):
            await message.answer_audio(
                audio=FSInputFile(audio_path),
                caption=caption,
                reply_markup=kb.options_keyboard(q["options"]),
            )
        else:
            # Аудио не найдено — продолжаем текстом, чтобы не падать
            await message.answer(
                caption + "\n\n⚠️ <i>(аудиофайл недоступен)</i>",
                reply_markup=kb.options_keyboard(q["options"]),
            )

    elif qtype == "choice":
        await state.set_state(Diagnostic.in_progress)
        await message.answer(
            progress + q["prompt"],
            reply_markup=kb.options_keyboard(q["options"]),
        )

    elif qtype == "text_input":
        await state.set_state(Diagnostic.waiting_text)
        await message.answer(progress + q["prompt"])

    elif qtype == "voice":
        await state.set_state(Diagnostic.waiting_voice)
        await message.answer(
            progress + q["prompt"],
            reply_markup=kb.skip_voice_keyboard(),
        )


async def _record_and_advance(
    state: FSMContext,
    q: dict,
    user_answer: str,
    is_error: bool,
    correct_answer: str = "",
) -> None:
    """Зафиксировать ответ в счётчиках/логе и перейти к следующему вопросу."""
    data = await state.get_data()
    zone = q.get("zone", "none")

    if zone in data["totals"]:
        data["totals"][zone] += 1
        if is_error:
            data["errors"][zone] += 1

    data["log"].append({
        "id": q["id"],
        "zone": zone,
        "prompt": q["prompt"],
        "user_answer": user_answer,
        "correct_answer": correct_answer,
        "is_error": is_error,
    })
    data["index"] += 1
    await state.update_data(
        totals=data["totals"], errors=data["errors"],
        log=data["log"], index=data["index"],
    )


async def _show_last_results(
    message: Message, state: FSMContext, user_id: int
) -> None:
    """Показать студенту результаты последней диагностики."""
    data = await state.get_data()
    result = data.get("last_result")
    if not result:
        result = await get_latest_session(user_id)
    if not result:
        await message.answer(
            "📭 Результаты не найдены. Пройдите диагностику заново.",
            reply_markup=kb.results_keyboard(),
        )
        return

    await state.set_state(Diagnostic.finished)
    await state.update_data(last_result=result)
    await message.answer(
        format_student_results(result),
        reply_markup=kb.results_keyboard(),
    )


async def _send_report_to_channel(message: Message, result: dict, session_id: int) -> None:
    """Отправить полный отчёт в Telegram-канал."""
    channel = settings.report_channel_target
    if not channel:
        logger.warning("REPORT_CHANNEL_ID не задан — отчёт не отправлен (сессия #%s)", session_id)
        return

    report = format_teacher_report(result)
    text = "📥 <b>Новая диагностика</b>\n\n" + report
    try:
        for chunk in _split_message(text):
            await message.bot.send_message(channel, chunk)
        voice = result.get("voice_file_link")
        if voice and os.path.exists(voice):
            await message.bot.send_voice(
                channel,
                FSInputFile(voice),
                caption=f"🎙️ Запись студента (сессия #{session_id})",
            )
        logger.info("Отчёт сессии #%s отправлен в канал %s", session_id, channel)
    except Exception as exc:
        me = await message.bot.get_me()
        logger.error(
            "Не удалось отправить отчёт в канал %s: %s. "
            "Добавьте @%s (id=%s) в канал как администратора с правом публиковать сообщения.",
            channel,
            exc,
            me.username,
            me.id,
        )


def _split_message(text: str, limit: int = 4096) -> list[str]:
    """Разбить длинный текст под лимит Telegram."""
    if len(text) <= limit:
        return [text]
    parts: list[str] = []
    while text:
        if len(text) <= limit:
            parts.append(text)
            break
        cut = text.rfind("\n", 0, limit)
        if cut <= 0:
            cut = limit
        parts.append(text[:cut])
        text = text[cut:].lstrip("\n")
    return parts


async def _finish(message: Message, state: FSMContext) -> None:
    """Подсчитать итоги, сохранить в БД и показать результаты."""
    data = await state.get_data()
    errors = data["errors"]
    totals = data["totals"]

    result = {
        "user_id": message.chat.id,
        "username": data.get("username"),
        "level": data["level"],
        "session_date": datetime.now().isoformat(timespec="seconds"),
        "fonetika_errors": errors["fonetika"],
        "fonetika_total": totals["fonetika"],
        "grammar_rod_errors": errors["rod"],
        "grammar_padezhi_errors": errors["padezhi"],
        "grammar_vid_errors": errors["vid"],
        "syntax_errors": errors["syntax"],
        "leksika_errors": errors["leksika"],
        "voice_file_link": data.get("voice_link"),
        "detailed_log": data["log"],
    }

    session_id = await save_session(result)
    result["id"] = session_id

    # Результаты студенту
    await message.answer(
        format_student_results(result),
        reply_markup=kb.results_keyboard(),
    )

    # Полный отчёт в канал для преподавателей
    await _send_report_to_channel(message, result, session_id)

    await state.set_state(Diagnostic.finished)
    await state.set_data({
        "last_result": result,
        "username": data.get("username"),
    })


# --------------------------------------------------------------------------- #
#  Команды и колбэки                                                          #
# --------------------------------------------------------------------------- #

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(Diagnostic.choosing_level)
    await state.update_data(username=message.from_user.username)
    await message.answer(WELCOME_TEXT, reply_markup=kb.level_keyboard())


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "ℹ️ <b>Справка</b>\n\n"
        "/start — начать диагностику\n"
        "/help — эта справка\n\n"
        "Бот проводит диагностику ошибок в русской речи. "
        "Просто нажимайте на кнопки с вариантами ответов."
    )


@router.callback_query(F.data.startswith("level:"))
async def on_level(callback: CallbackQuery, state: FSMContext) -> None:
    level = callback.data.split(":", 1)[1]
    username = (await state.get_data()).get("username") or callback.from_user.username
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer(f"Уровень {level} выбран")
    await _start_session(callback.message, state, level, username=username)


@router.callback_query(Diagnostic.in_progress, F.data.startswith("ans:"))
async def on_answer(callback: CallbackQuery, state: FSMContext) -> None:
    # Защита от повторного нажатия на уже отвеченный вопрос
    if callback.message.reply_markup is None:
        await callback.answer()
        return

    data = await state.get_data()
    questions = data["questions"]
    index = data["index"]
    if index >= len(questions):
        await callback.answer()
        return

    q = questions[index]
    await callback.message.edit_reply_markup(reply_markup=None)
    opt_idx = int(callback.data.split(":", 1)[1])
    if opt_idx >= len(q["options"]):
        await callback.answer()
        return

    chosen = q["options"][opt_idx]
    is_error = not chosen["correct"]
    correct_text = next((o["text"] for o in q["options"] if o["correct"]), "")

    # Визуальная обратная связь
    mark = "✅ Верно" if not is_error else "❌ Ошибка"
    feedback = f"\n\n<b>Ваш ответ:</b> {chosen['text']} — {mark}"
    try:
        if callback.message.audio:
            await callback.message.edit_caption(
                caption=(callback.message.caption or "") + feedback,
                reply_markup=None,
            )
        else:
            await callback.message.edit_text(
                (callback.message.html_text or callback.message.text or "") + feedback,
                reply_markup=None,
            )
    except Exception:  # noqa: BLE001
        pass

    await callback.answer()
    await _record_and_advance(state, q, chosen["text"], is_error, correct_text)
    await _send_question(callback.message, state)


@router.message(Diagnostic.in_progress, F.text)
async def on_text_during_choice(message: Message) -> None:
    await message.answer(
        "👆 Пожалуйста, выберите ответ с помощью <b>кнопок</b> под сообщением."
    )


@router.message(Diagnostic.waiting_text, F.text)
async def on_text_answer(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    q = data["questions"][data["index"]]
    user_answer = message.text.strip()
    is_error = _normalize(user_answer) != _normalize(q["answer"])
    mark = "✅ Верно!" if not is_error else f"❌ Эталон: «{q['answer']}»"
    await message.answer(f"<b>Ваш ответ:</b> {user_answer}\n{mark}")
    await _record_and_advance(state, q, user_answer, is_error, q["answer"])
    await _send_question(message, state)


@router.message(Diagnostic.waiting_voice, F.voice)
async def on_voice_answer(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    q = data["questions"][data["index"]]

    os.makedirs(settings.VOICES_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{message.from_user.id}_{ts}.ogg"
    path = os.path.join(settings.VOICES_DIR, filename)

    try:
        file = await message.bot.get_file(message.voice.file_id)
        await message.bot.download_file(file.file_path, destination=path)
        await state.update_data(voice_link=path)
        await message.answer("🎙️ Спасибо! Ваша запись сохранена.")
    except Exception:  # noqa: BLE001
        await message.answer("⚠️ Не удалось сохранить запись, продолжаем.")

    await _record_and_advance(state, q, "[голосовое сообщение]", False)
    await _send_question(message, state)


@router.message(Diagnostic.waiting_voice)
async def on_voice_wrong_type(message: Message) -> None:
    await message.answer(
        "🎙️ Пожалуйста, отправьте <b>голосовое сообщение</b> со словом «сыр» "
        "или нажмите «Пропустить»."
    )


@router.callback_query(Diagnostic.waiting_voice, F.data == "skip_voice")
async def on_skip_voice(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    q = data["questions"][data["index"]]
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Пропущено")
    await _record_and_advance(state, q, "[пропущено]", False)
    await _send_question(callback.message, state)


# --------------------------------------------------------------------------- #
#  Результаты: рестарт и тренировки                                           #
# --------------------------------------------------------------------------- #

@router.callback_query(F.data == "restart")
async def on_restart(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(Diagnostic.choosing_level)
    await state.update_data(username=callback.from_user.username)
    await callback.answer()
    await callback.message.answer(WELCOME_TEXT, reply_markup=kb.level_keyboard())


TRAINING_CONTENT = {
    "soft": (
        "🗣️ <b>Твёрдые и мягкие согласные</b>\n\n"
        "Мягкость обозначается буквами <b>ь, е, ё, ю, я, и</b>.\n\n"
        "• мат (твёрдо) — мать (мягко)\n"
        "• быт — быть\n"
        "• угол — уголь\n"
        "• мел — мель\n\n"
        "💡 Произносите слова парами и слушайте разницу."
    ),
    "rod": (
        "📚 <b>Род существительных</b>\n\n"
        "• <b>Мужской</b> (он): стол, папа, дом → <b>мой</b>\n"
        "• <b>Женский</b> (она): книга, мама, школа → <b>моя</b>\n"
        "• <b>Средний</b> (оно): окно, пальто, море → <b>моё</b>\n\n"
        "💡 Смотрите на окончание: -а/-я → ж.р., -о/-е → ср.р., согласный → м.р."
    ),
    "padezhi": (
        "🧭 <b>Падежи и предлоги</b>\n\n"
        "• Где? Я живу <b>в Туркменистане</b> (предложный)\n"
        "• Куда? Иду <b>в школу</b> (винительный)\n"
        "• Скучаю <b>по тебе</b> (а не «за тобой»)\n"
        "• Книга лежит <b>на</b> столе\n\n"
        "💡 «в/на» + место → предложный падеж (где?)."
    ),
    "syntax": (
        "📝 <b>Порядок слов</b>\n\n"
        "Базовый порядок в русском: <b>КТО → ДЕЛАЕТ → ЧТО</b>\n\n"
        "• ✅ Я читаю книгу\n"
        "• ❌ Я книгу читаю\n"
        "• ✅ Он учится в университете\n\n"
        "💡 Подлежащее → сказуемое → дополнение."
    ),
}


@router.callback_query(F.data == "training")
async def on_training(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.answer(
        "🏋️ <b>Тренировочные упражнения</b>\n\nВыберите тему для повторения:",
        reply_markup=kb.training_keyboard(),
    )


@router.callback_query(F.data.startswith("train:"))
async def on_training_topic(callback: CallbackQuery, state: FSMContext) -> None:
    topic = callback.data.split(":", 1)[1]
    await callback.answer()
    if topic == "back":
        await _show_last_results(callback.message, state, callback.from_user.id)
        return
    content = TRAINING_CONTENT.get(topic, "Скоро здесь появятся упражнения.")
    await callback.message.answer(content, reply_markup=kb.back_to_training_keyboard())
