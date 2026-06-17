"""Конфигурация приложения из переменных окружения (.env)."""
from functools import lru_cache
from urllib.parse import quote

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Настройки бота-диагноста."""

    # Telegram
    TELEGRAM_BOT_TOKEN: str = ""
    ADMIN_IDS: str = ""  # Список ID администраторов через запятую
    REPORT_CHANNEL_ID: str = ""  # ID канала для отчётов (-100...)
    TELEGRAM_PROXY: str | None = None  # socks5://user:pass@host:port или host:port:user:pass

    # Пути / хранилище
    DATABASE_PATH: str = "diagnostics.db"
    AUDIO_DIR: str = "audio"
    VOICES_DIR: str = "voices"

    model_config = {"env_file": ".env", "extra": "ignore"}

    @property
    def admin_ids_list(self) -> list[int]:
        """Список ID администраторов (поддержка нескольких преподавателей)."""
        if not self.ADMIN_IDS:
            return []
        return [int(x.strip()) for x in self.ADMIN_IDS.split(",") if x.strip()]

    @property
    def report_channel_target(self) -> str | int | None:
        """Канал для отчётов: @username или числовой ID (-100...)."""
        raw = (self.REPORT_CHANNEL_ID or "").strip()
        if not raw:
            return None
        if raw.startswith("@"):
            return raw
        return int(raw)

    @property
    def report_channel_id(self) -> int | None:
        """Числовой ID канала (если задан @username — None)."""
        target = self.report_channel_target
        if isinstance(target, int):
            return target
        return None

    @property
    def telegram_proxy_url(self) -> str | None:
        """Нормализовать прокси для Telegram API.

        Поддерживаем:
        - socks5://user:pass@host:port (или http://...)
        - host:port:user:pass (удобный формат из панелей)
        """
        raw = (self.TELEGRAM_PROXY or "").strip()
        if not raw:
            return None
        if "://" in raw:
            return raw
        # host:port:user:pass
        parts = raw.split(":")
        if len(parts) == 4:
            host, port, user, password = parts
            user_q = quote(user, safe="")
            pass_q = quote(password, safe="")
            return f"socks5://{user_q}:{pass_q}@{host}:{port}"
        if len(parts) == 2:
            host, port = parts
            return f"socks5://{host}:{port}"
        return raw


@lru_cache
def get_settings() -> Settings:
    return Settings()
