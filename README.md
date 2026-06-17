# 🇷🇺 Бот диагностики русской речи

Telegram-бот для диагностики интерференционных ошибок в русской речи у
туркменоязычных студентов. Бот проводит проверку по уровням **A1 / A2 / B1**
и формирует отчёт с персонализированными рекомендациями, а также детальный
отчёт для преподавателя в Telegram-канал.

Бот: [@tgBOTvalyrianst_bot](https://t.me/tgBOTvalyrianst_bot)

## Возможности

- 🎧 **Фонетика** — задания с аудио (твёрдые/мягкие согласные, редукция, [ы], интонация, ударение).
- 🎙️ **Запись голоса** (уровень B1) — студент произносит слово «сыр», файл сохраняется.
- 📝 **Грамматика** — род, падежи и предлоги, вид глагола.
- 🔀 **Синтаксис** — порядок слов (выбор + ввод предложения).
- 📖 **Лексика** — ложные друзья и интерференция.
- 📊 **Результаты** — подсчёт ошибок по зонам + рекомендации.
- 🏋️ **Тренировочные упражнения** — памятки по темам.
- 👨‍🏫 **Админ-панель** (`/admin`) — статистика, отчёты, экспорт CSV/JSON.
- 📢 **Канал отчётов** — полный лог диагностики уходит в `REPORT_CHANNEL_ID`.

## Быстрый старт (локально, Windows)

```powershell
cd tgBOT@valyrianst
copy .env.example .env
# заполните .env; TELEGRAM_PROXY — только если Telegram недоступен напрямую
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python bot.py
```

Или двойной клик по `start.bat`.

## Продакшен (Linux + systemd)

Репозиторий: [SiteCraftorCPP/tgBOT-valyrianst](https://github.com/SiteCraftorCPP/tgBOT-valyrianst)

**На сервере прокси не используется** — в `.env` оставьте `TELEGRAM_PROXY=` пустым.

### Автоустановка

```bash
sudo git clone https://github.com/SiteCraftorCPP/tgBOT-valyrianst.git /opt/tgBOT-valyrianst
cd /opt/tgBOT-valyrianst
sudo bash deploy/install.sh
sudo nano /opt/tgBOT-valyrianst/.env
sudo systemctl start tgbot-valyrianst
sudo systemctl status tgbot-valyrianst
```

### Ручная установка systemd

```bash
sudo cp deploy/tgbot-valyrianst.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable tgbot-valyrianst
sudo systemctl start tgbot-valyrianst
sudo journalctl -u tgbot-valyrianst -f
```

### Переменные окружения (`.env`)

| Переменная | Описание |
|------------|----------|
| `TELEGRAM_BOT_TOKEN` | Токен бота |
| `ADMIN_IDS` | ID преподавателей через запятую |
| `REPORT_CHANNEL_ID` | ID канала для отчётов (`-100...`), бот — админ канала |
| `TELEGRAM_PROXY` | **Пусто на проде.** Только для локальной разработки |
| `DATABASE_PATH` | Путь к SQLite (по умолчанию `diagnostics.db`) |

## Команды бота

- `/start` — начать диагностику
- `/help` — справка
- `/admin` — панель преподавателя (только `ADMIN_IDS`)

## Структура

```
├── bot.py
├── config.py
├── database.py
├── questions.py
├── handlers/
├── audio/              # mp3-материалы
├── deploy/             # systemd unit + install.sh
├── .env.example
└── requirements.txt
```
