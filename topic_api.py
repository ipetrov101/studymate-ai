"""Поиск учебной информации через Wikimedia REST API."""

import html
import re
from urllib.parse import quote

import httpx

API_URL = "https://ru.wikipedia.org/w/rest.php/v1/search/page"
TIMEOUT = 10.0
RESULT_LIMIT = 3

HEADERS = {
    "User-Agent": (
        "StudyMateAI/1.0 "
        "(educational project; "
        "https://github.com/ipetrov101/studymate-ai)"
    )
}


class TopicAPIError(Exception):
    """Базовая ошибка при обращении к API."""


class TopicTimeoutError(TopicAPIError):
    """Превышено время ожидания ответа."""


class TopicNetworkError(TopicAPIError):
    """Ошибка сетевого взаимодействия."""


class TopicHTTPError(TopicAPIError):
    """Сервер вернул ошибочный HTTP-статус."""


class TopicResponseError(TopicAPIError):
    """Получен некорректный ответ API."""


def _clean_excerpt(value):
    """Удаляет HTML-разметку из фрагмента статьи."""
    without_tags = re.sub(r"<[^>]*>", "", value)
    return html.unescape(without_tags).strip()


def search_topic(query, transport=None):
    """Ищет статьи по теме и возвращает подготовленные результаты."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Тема поиска не должна быть пустой.")

    params = {
        "q": query.strip(),
        "limit": RESULT_LIMIT,
    }

    try:
        with httpx.Client(
            timeout=TIMEOUT,
            verify=True,
            transport=transport,
            headers=HEADERS,
        ) as client:
            response = client.get(API_URL, params=params)
            response.raise_for_status()
            data = response.json()

    except httpx.TimeoutException as error:
        raise TopicTimeoutError(
            "Превышено время ожидания ответа от Wikimedia."
        ) from error

    except httpx.HTTPStatusError as error:
        raise TopicHTTPError(
            f"Сервер Wikimedia вернул HTTP-статус {error.response.status_code}."
        ) from error

    except httpx.RequestError as error:
        raise TopicNetworkError("Не удалось связаться с Wikimedia API.") from error

    except ValueError as error:
        raise TopicResponseError("Сервер вернул некорректный JSON.") from error

    if not isinstance(data, dict) or not isinstance(data.get("pages"), list):
        raise TopicResponseError("В ответе API отсутствует корректный список страниц.")

    results = []

    for page in data["pages"]:
        if not isinstance(page, dict):
            raise TopicResponseError("Некорректный формат найденной статьи.")

        title = page.get("title")
        key = page.get("key")
        excerpt = page.get("excerpt")

        if (
            not isinstance(title, str)
            or not title.strip()
            or not isinstance(key, str)
            or not key.strip()
            or not isinstance(excerpt, str)
        ):
            raise TopicResponseError("В ответе статьи отсутствуют обязательные данные.")

        description = page.get("description")
        if not isinstance(description, str):
            description = ""

        page_key = quote(key.strip().replace(" ", "_"), safe="")

        results.append(
            {
                "title": title.strip(),
                "description": description.strip(),
                "excerpt": _clean_excerpt(excerpt),
                "url": f"https://ru.wikipedia.org/wiki/{page_key}",
            }
        )

    return results
