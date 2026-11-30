from __future__ import annotations

import requests


class GeoNexoAPIError(RuntimeError):
    pass


class GeoNexoAPI:
    """Thin HTTP client; analysis and validation remain server-side."""
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def _get(self, path: str, **kwargs):
        return self._request("GET", path, **kwargs)

    def _post(self, path: str, **kwargs):
        return self._request("POST", path, **kwargs)

    def _request(self, method: str, path: str, **kwargs):
        try:
            response = requests.request(method, self.base_url + path, timeout=kwargs.pop("timeout", 60), **kwargs)
        except requests.RequestException as exc:
            raise GeoNexoAPIError(f"Não foi possível conectar a {self.base_url}: {exc}") from exc
        try:
            payload = response.json()
        except ValueError as exc:
            raise GeoNexoAPIError(f"Backend retornou resposta não JSON (HTTP {response.status_code})") from exc
        if not response.ok:
            error = payload.get("error", {})
            raise GeoNexoAPIError(f"{error.get('code', response.status_code)}: {error.get('message', 'falha na API')}")
        return payload

    def wells(self):
        return self._get("/api/v1/wells")

    def intervals(self, well_id: str, row_start: int, row_count: int):
        return self._get(f"/api/v1/wells/{well_id}/intervals", params={"row_start": row_start, "row_count": row_count})

    def analyze(self, well_id: str, row_start: int, row_count: int, threshold: float, seed: int = 7):
        return self._post("/api/v1/analyze", json={"well_id": well_id, "row_start": row_start, "row_count": row_count, "uncertainty_threshold": threshold, "seed": seed})

    def evaluate(self, well_id: str, row_start: int, row_count: int, mask_type: str, fraction: float, seed: int):
        return self._post("/api/v1/lab/evaluate", json={"well_id": well_id, "row_start": row_start, "row_count": row_count, "mask_type": mask_type, "mask_fraction": fraction, "seed": seed})
