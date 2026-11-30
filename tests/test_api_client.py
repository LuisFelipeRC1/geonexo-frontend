from unittest.mock import Mock

import pytest

from geonexo.api_client import GeoNexoAPI, GeoNexoAPIError


def test_client_uses_versioned_api(monkeypatch):
    response = Mock(ok=True)
    response.json.return_value = [{"well_id": "tatu22"}]
    calls = []
    def request(method, url, **kwargs):
        calls.append((method, url, kwargs))
        return response
    monkeypatch.setattr("geonexo.api_client.requests.request", request)
    client = GeoNexoAPI("http://localhost:8000/")
    assert client.wells()[0]["well_id"] == "tatu22"
    assert calls[0][1] == "http://localhost:8000/api/v1/wells"


def test_client_formats_structured_api_errors(monkeypatch):
    response = Mock(ok=False, status_code=503)
    response.json.return_value = {"error": {"code": "service_unavailable", "message": "Modelo indisponível"}}
    monkeypatch.setattr("geonexo.api_client.requests.request", lambda *args, **kwargs: response)
    with pytest.raises(GeoNexoAPIError, match="service_unavailable: Modelo indisponível"):
        GeoNexoAPI("http://localhost:8000").analyze("tatu22", 0, 32, .08)
