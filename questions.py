"""Банк диагностических заданий по блокам и уровням (A1/A2/B1).

Каждое задание — словарь со структурой:
    {
        "id":      уникальный идентификатор,
        "type":    "audio" | "choice" | "text_input" | "voice",
        "zone":    зона диагностики для подсчёта ошибок
                   (fonetika | rod | padezhi | vid | syntax | leksika | none),
        "prompt":  текст задания,
        "audio":   имя mp3-файла в папке audio (только для type=audio),
        "options": [{"text": str, "correct": bool}, ...]  (для choice/audio),
        "answer":  эталонный ответ (для text_input),
    }

Зоны и итоговые поля в БД:
    fonetika  -> fonetika_errors / fonetika_total (зависит от уровня)
    rod       -> grammar_rod_errors        (6 заданий)
    padezhi   -> grammar_padezhi_errors    (4 задания)
    vid       -> grammar_vid_errors        (4 задания)
    syntax    -> syntax_errors             (3 задания)
    leksika   -> leksika_errors            (3 задания)
"""
from __future__ import annotations

# --------------------------------------------------------------------------- #
#  БЛОК 1-4. Фонетика (по уровням)                                            #
# --------------------------------------------------------------------------- #

PHONETICS: dict[str, list[dict]] = {
    "A1": [
        {
            "id": "ph_a1_mat",
            "type": "audio",
            "zone": "fonetika",
            "audio": "Мат_Мать.mp3",
            "prompt": "🎧 Задание 1.1\nПрослушайте слово и выберите правильный вариант написания.",
            "options": [
                {"text": "Мат", "correct": False},
                {"text": "Мать", "correct": True},
            ],
        },
        {
            "id": "ph_a1_byt",
            "type": "audio",
            "zone": "fonetika",
            "audio": "Быт_Быть.mp3",
            "prompt": "🎧 Задание 1.2\nПрослушайте слово и выберите правильный вариант написания.",
            "options": [
                {"text": "Быт", "correct": False},
                {"text": "Быть", "correct": True},
            ],
        },
        {
            "id": "ph_a1_mil",
            "type": "audio",
            "zone": "fonetika",
            "audio": "Мил_Мыл.mp3",
            "prompt": "🎧 Задание 1.3\nПрослушайте слово. Какой звук вы услышали?",
            # ПРИМЕЧАНИЕ: при необходимости поменяйте правильный вариант под аудиофайл.
            "options": [
                {"text": "Мил", "correct": True},
                {"text": "Мыл", "correct": False},
            ],
        },
    ],
    "A2": [
        {
            "id": "ph_a2_moloko",
            "type": "audio",
            "zone": "fonetika",
            "audio": "[малако].mp3",
            "prompt": "🎧 Задание 2.1\nПослушайте, как слово звучит в обычной русской речи. "
                      "Выберите правильный вариант написания.",
            "options": [
                {"text": "Молоко", "correct": True},
                {"text": "Малако", "correct": False},
            ],
        },
        {
            "id": "ph_a2_derevo",
            "type": "audio",
            "zone": "fonetika",
            "audio": "[дерево].mp3",
            "prompt": "🎧 Задание 2.2\nВыберите правильный вариант написания.",
            "options": [
                {"text": "Дерево", "correct": True},
                {"text": "Дирево", "correct": False},
            ],
        },
        {
            "id": "ph_a2_korova",
            "type": "audio",
            "zone": "fonetika",
            "audio": "[карова].mp3",
            "prompt": "🎧 Задание 2.3\nВыберите правильный вариант написания.",
            "options": [
                {"text": "Корова", "correct": True},
                {"text": "Карова", "correct": False},
            ],
        },
    ],
    "B1": [
        {
            "id": "ph_b1_syr",
            "type": "audio",
            "zone": "fonetika",
            "audio": "[Сыыр].mp3",
            "prompt": "🎧 Задание 3.1\nПрослушайте слово и выберите правильный вариант.",
            "options": [
                {"text": "Сыр", "correct": True},
                {"text": "Сир", "correct": False},
            ],
        },
        {
            "id": "ph_b1_intonation",
            "type": "audio",
            "zone": "fonetika",
            "audio": "Он пришел вопрос.mp3",
            "prompt": "🎧 Задание 3.2\nПрослушайте предложение. Это утверждение или вопрос?",
            "options": [
                {"text": "Он пришёл.", "correct": False},
                {"text": "Он пришёл?", "correct": True},
            ],
        },
    ],
}

# БЛОК 4. Ударение — для всех уровней.
STRESS: list[dict] = [
    {
        "id": "ph_stress_zvonit",
        "type": "audio",
        "zone": "fonetika",
        "audio": "ЗвонИт.mp3",
        "prompt": "🎧 Задание 4.1\nПрослушайте слово. На какой слог падает ударение?",
        "options": [
            {"text": "На первый слог (звОнит)", "correct": False},
            {"text": "На второй слог (звонИт)", "correct": True},
        ],
    },
]

# Голосовая запись студента (только B1, не оценивается, сохраняется преподавателю).
VOICE_TASK: dict = {
    "id": "ph_b1_voice",
    "type": "voice",
    "zone": "none",
    "prompt": "🎙️ Задание 3.3\nТеперь ваша очередь. Произнесите слово «сыр» и отправьте "
              "голосовое сообщение.\n\nПреподаватель сможет прослушать вашу запись позже.",
}

# --------------------------------------------------------------------------- #
#  БЛОК 5. Грамматика — род существительных (6 заданий)                       #
# --------------------------------------------------------------------------- #

ROD: list[dict] = [
    {
        "id": "rod_stol", "type": "choice", "zone": "rod",
        "prompt": "📝 Выберите правильное притяжательное местоимение:\n\n«__________ стол»",
        "options": [
            {"text": "Мой", "correct": True},
            {"text": "Моя", "correct": False},
            {"text": "Моё", "correct": False},
        ],
    },
    {
        "id": "rod_kniga", "type": "choice", "zone": "rod",
        "prompt": "📝 Выберите правильное притяжательное местоимение:\n\n«__________ книга»",
        "options": [
            {"text": "Мой", "correct": False},
            {"text": "Моя", "correct": True},
            {"text": "Моё", "correct": False},
        ],
    },
    {
        "id": "rod_okno", "type": "choice", "zone": "rod",
        "prompt": "📝 Выберите правильное притяжательное местоимение:\n\n«__________ окно»",
        "options": [
            {"text": "Мой", "correct": False},
            {"text": "Моя", "correct": False},
            {"text": "Моё", "correct": True},
        ],
    },
    {
        "id": "rod_palto", "type": "choice", "zone": "rod",
        "prompt": "📝 Выберите правильное притяжательное местоимение:\n\n«__________ пальто»",
        "options": [
            {"text": "Мой", "correct": False},
            {"text": "Моя", "correct": False},
            {"text": "Моё", "correct": True},
        ],
    },
    {
        "id": "rod_mama", "type": "choice", "zone": "rod",
        "prompt": "📝 Выберите правильное притяжательное местоимение:\n\n«__________ мама»",
        "options": [
            {"text": "Мой", "correct": False},
            {"text": "Моя", "correct": True},
            {"text": "Моё", "correct": False},
        ],
    },
    {
        "id": "rod_papa", "type": "choice", "zone": "rod",
        "prompt": "📝 Выберите правильное притяжательное местоимение:\n\n«__________ папа»",
        "options": [
            {"text": "Мой", "correct": True},
            {"text": "Моя", "correct": False},
            {"text": "Моё", "correct": False},
        ],
    },
]

# --------------------------------------------------------------------------- #
#  БЛОК 6. Грамматика — падежи и предлоги (4 задания)                         #
# --------------------------------------------------------------------------- #

PADEZHI: list[dict] = [
    {
        "id": "pad_zhivu", "type": "choice", "zone": "padezhi",
        "prompt": "📝 Завершите предложение:\n\n«Я живу __________»",
        "options": [
            {"text": "Туркменистан", "correct": False},
            {"text": "в Туркменистан", "correct": False},
            {"text": "в Туркменистане", "correct": True},
        ],
    },
    {
        "id": "pad_idu", "type": "choice", "zone": "padezhi",
        "prompt": "📝 Завершите предложение:\n\n«Иду __________»",
        "options": [
            {"text": "школа", "correct": False},
            {"text": "в школу", "correct": True},
            {"text": "на школу", "correct": False},
        ],
    },
    {
        "id": "pad_skuchayu", "type": "choice", "zone": "padezhi",
        "prompt": "📝 Завершите предложение:\n\n«Скучаю __________»",
        "options": [
            {"text": "за тобой", "correct": False},
            {"text": "по тебе", "correct": True},
            {"text": "тебя", "correct": False},
        ],
    },
    {
        "id": "pad_stole", "type": "choice", "zone": "padezhi",
        "prompt": "📝 Завершите предложение:\n\n«Книга лежит __________ столе»",
        "options": [
            {"text": "на", "correct": True},
            {"text": "в", "correct": False},
            {"text": "за", "correct": False},
        ],
    },
]

# --------------------------------------------------------------------------- #
#  БЛОК 7. Грамматика — вид глагола (4 задания)                               #
# --------------------------------------------------------------------------- #

VID: list[dict] = [
    {
        "id": "vid_vchera", "type": "choice", "zone": "vid",
        "prompt": "📝 Выберите правильную форму глагола:\n\n«Вчера я __________ домашнее задание.»",
        "options": [
            {"text": "делал", "correct": False},
            {"text": "сделал", "correct": True},
        ],
    },
    {
        "id": "vid_vecher", "type": "choice", "zone": "vid",
        "prompt": "📝 Выберите правильную форму глагола:\n\n«Каждый вечер я __________ телевизор.»",
        "options": [
            {"text": "смотрел", "correct": False},
            {"text": "смотрю", "correct": True},
        ],
    },
    {
        "id": "vid_zavtra", "type": "choice", "zone": "vid",
        "prompt": "📝 Выберите правильную форму глагола:\n\n«Завтра я __________ письмо.»",
        "options": [
            {"text": "писал", "correct": False},
            {"text": "напишу", "correct": True},
        ],
    },
    {
        "id": "vid_obychno", "type": "choice", "zone": "vid",
        "prompt": "📝 Выберите правильную форму глагола:\n\n«Обычно я __________ в 7 утра.»",
        "options": [
            {"text": "встаю", "correct": True},
            {"text": "встал", "correct": False},
        ],
    },
]

# --------------------------------------------------------------------------- #
#  БЛОК 8. Синтаксис — порядок слов (3 задания)                               #
# --------------------------------------------------------------------------- #

SYNTAX: list[dict] = [
    {
        "id": "syn_chitayu", "type": "choice", "zone": "syntax",
        "prompt": "📝 «Я книгу читаю» — это правильно?",
        "options": [
            {"text": "Да, правильно", "correct": False},
            {"text": "Нет, правильно: «Я читаю книгу»", "correct": True},
        ],
    },
    {
        "id": "syn_universitet", "type": "choice", "zone": "syntax",
        "prompt": "📝 «Он университете учится» — как правильно?",
        "options": [
            {"text": "Он университете учится", "correct": False},
            {"text": "Он учится в университете", "correct": True},
            {"text": "В университете он учится", "correct": True},
        ],
    },
    {
        "id": "syn_rearrange", "type": "text_input", "zone": "syntax",
        "prompt": "✍️ Переставьте слова в правильном порядке и напишите предложение.\n\n"
                  "Слова: «книгу, читает, она»",
        "answer": "она читает книгу",
    },
]

# --------------------------------------------------------------------------- #
#  БЛОК 9. Лексика — ложные друзья / интерференция (3 задания)                #
# --------------------------------------------------------------------------- #

LEKSIKA: list[dict] = [
    {
        "id": "lex_god", "type": "choice", "zone": "leksika",
        "prompt": "📖 Что означает русское слово «год»?",
        "options": [
            {"text": "Праздник", "correct": False},
            {"text": "Время года", "correct": False},
            {"text": "Календарный год (12 месяцев)", "correct": True},
        ],
    },
    {
        "id": "lex_dver", "type": "choice", "zone": "leksika",
        "prompt": "📖 Что означает фраза «Осторожно, дверь закрывается»?",
        "options": [
            {"text": "Дверь закрывается, будьте внимательны", "correct": True},
            {"text": "Закрой дверь осторожно", "correct": False},
            {"text": "Дверь сломана", "correct": False},
        ],
    },
    {
        "id": "lex_nedelya", "type": "choice", "zone": "leksika",
        "prompt": "📖 Что означает русское слово «неделя»?",
        "options": [
            {"text": "Семь дней", "correct": True},
            {"text": "Выходной день", "correct": False},
            {"text": "Понедельник", "correct": False},
        ],
    },
]


# --------------------------------------------------------------------------- #
#  Сборка сессии под конкретный уровень                                       #
# --------------------------------------------------------------------------- #

def build_session(level: str) -> list[dict]:
    """Собрать упорядоченный список заданий для выбранного уровня."""
    questions: list[dict] = []

    # Фонетика выбранного уровня
    questions.extend(PHONETICS.get(level, []))
    # Ударение — для всех уровней
    questions.extend(STRESS)
    # Запись голоса — только для B1
    if level == "B1":
        questions.append(VOICE_TASK)

    # Грамматика и далее — одинаково для всех уровней
    questions.extend(ROD)
    questions.extend(PADEZHI)
    questions.extend(VID)
    questions.extend(SYNTAX)
    questions.extend(LEKSIKA)

    return questions


# Подписи зон для отчётов
ZONE_LABELS = {
    "fonetika": "Фонетика",
    "rod": "Грамматика — род существительных",
    "padezhi": "Грамматика — падежи и предлоги",
    "vid": "Грамматика — вид глагола",
    "syntax": "Синтаксис (порядок слов)",
    "leksika": "Лексика",
}
