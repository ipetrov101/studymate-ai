"""Автоматические тесты поиска учебных тем."""

import httpx
import pytest

import topic_api


def test_search_topic_success():
    captured = {}

    def handler(request):
        captured["request"] = request

        return httpx.Response(
            200,
            json={
                "pages": [
                    {
                        "title": "Алгоритм быстрой сортировки",
                        "key": "Алгоритм_быстрой_сортировки",
                        "excerpt": (
                            '<span class="searchmatch">Алгоритм</span> '
                            "сортировки данных."
                        ),
                        "description": "Алгоритм сортировки.",
                    }
                ]
            },
            request=request,
        )

    transport = httpx.MockTransport(handler)

    results = topic_api.search_topic(
        "алгоритмы сортировки",
        transport=transport,
    )

    request = captured["request"]

    assert request.method == "GET"
    assert request.url.scheme == "https"
    assert request.url.host == "ru.wikipedia.org"
    assert request.url.path == "/w/rest.php/v1/search/page"
    assert request.url.params["q"] == "алгоритмы сортировки"
    assert request.url.params["limit"] == "3"

    assert len(results) == 1
    assert results[0]["title"] == "Алгоритм быстрой сортировки"
    assert results[0]["description"] == "Алгоритм сортировки."
    assert results[0]["excerpt"] == "Алгоритм сортировки данных."
    assert results[0]["url"].startswith("https://ru.wikipedia.org/wiki/")


def test_search_topic_timeout():
    def handler(request):
        raise httpx.ReadTimeout("Таймаут", request=request)

    transport = httpx.MockTransport(handler)

    with pytest.raises(topic_api.TopicTimeoutError):
        topic_api.search_topic("Python", transport=transport)


def test_search_topic_network_error():
    def handler(request):
        raise httpx.ConnectError("Нет соединения", request=request)

    transport = httpx.MockTransport(handler)

    with pytest.raises(topic_api.TopicNetworkError):
        topic_api.search_topic("Python", transport=transport)


def test_search_topic_http_error():
    def handler(request):
        return httpx.Response(
            503,
            json={"error": "Service unavailable"},
            request=request,
        )

    transport = httpx.MockTransport(handler)

    with pytest.raises(
        topic_api.TopicHTTPError,
        match="503",
    ):
        topic_api.search_topic("Python", transport=transport)


def test_search_topic_invalid_json():
    def handler(request):
        return httpx.Response(
            200,
            text="Некорректный JSON",
            request=request,
        )

    transport = httpx.MockTransport(handler)

    with pytest.raises(topic_api.TopicResponseError):
        topic_api.search_topic("Python", transport=transport)


def test_search_topic_missing_required_data():
    def handler(request):
        return httpx.Response(
            200,
            json={"pages": [{"title": "Python"}]},
            request=request,
        )

    transport = httpx.MockTransport(handler)

    with pytest.raises(topic_api.TopicResponseError):
        topic_api.search_topic("Python", transport=transport)


def test_search_topic_no_results():
    def handler(request):
        return httpx.Response(
            200,
            json={"pages": []},
            request=request,
        )

    transport = httpx.MockTransport(handler)

    results = topic_api.search_topic(
        "несуществующая тема",
        transport=transport,
    )

    assert results == []


def test_search_topic_rejects_empty_query():
    with pytest.raises(ValueError):
        topic_api.search_topic("   ")


@pytest.mark.parametrize("data", [{}, {"pages": [None]}])
def test_invalid_page_structure(data):
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=data))
    with pytest.raises(topic_api.TopicResponseError):
        topic_api.search_topic("Python", transport)


def test_optional_description():
    page = {"key": "Python", "title": "Python", "excerpt": "Язык", "description": None}
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"pages": [page]})
    )
    assert topic_api.search_topic("Python", transport)[0]["description"] == ""
