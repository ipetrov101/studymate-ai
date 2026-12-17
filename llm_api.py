"""Клиент Chat Completions для учебного чата."""

import os
from pathlib import Path

import httpx
from dotenv import dotenv_values

ENV_FILE = Path(__file__).with_name(".env")
TIMEOUT = 30.0


class ChatError(Exception):
    """Ошибка чата, которую можно показать пользователю."""


class ChatClient:
    def __init__(self, base_url, model, key, transport=None):
        try:
            url = httpx.URL(base_url)
        except httpx.InvalidURL:
            raise ChatError("Проверьте LLM_BASE_URL.") from None
        if (
            url.scheme != "https"
            or not url.host
            or url.userinfo
            or url.query
            or url.fragment
        ):
            raise ChatError("Укажите базовый HTTPS-адрес в LLM_BASE_URL.")
        if not key.isascii() or not key.isprintable() or " " in key:
            raise ChatError("Проверьте LLM_API_KEY.")
        self.endpoint = base_url.rstrip("/") + "/chat/completions"
        self.model = model
        self.key = key
        self.transport = transport

    @classmethod
    def from_env(cls):
        try:
            settings = dotenv_values(ENV_FILE, interpolate=False)
        except (OSError, UnicodeError):
            raise ChatError("Не удалось прочитать .env.") from None

        def required(name):
            value = (os.getenv(name, settings.get(name)) or "").strip()
            if not value:
                raise ChatError(f"Задайте {name} в .env или окружении.")
            return value

        return cls(
            required("LLM_BASE_URL"), required("LLM_MODEL"), required("LLM_API_KEY")
        )

    def complete(self, messages):
        """Отправляет историю и возвращает только текст ответа."""
        try:
            with httpx.Client(timeout=TIMEOUT, transport=self.transport) as client:
                response = client.post(
                    self.endpoint,
                    headers={"Authorization": f"Bearer {self.key}"},
                    json={"model": self.model, "messages": messages},
                )
                response.raise_for_status()
        except httpx.TimeoutException:
            raise ChatError("Истекло время ожидания ответа модели.") from None
        except httpx.HTTPStatusError as error:
            raise ChatError(
                f"Сервис модели вернул HTTP {error.response.status_code}."
            ) from None
        except httpx.RequestError:
            raise ChatError("Не удалось подключиться к сервису модели.") from None

        try:
            text = response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError):
            raise ChatError("Некорректный ответ сервиса модели.") from None
        if not isinstance(text, str) or not text.strip():
            raise ChatError("Модель не вернула текст.")
        return text.strip()
