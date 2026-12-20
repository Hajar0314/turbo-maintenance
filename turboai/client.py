"""Client Python de l'API TurboAI (utilisé par l'interface Streamlit)."""
import httpx

RAG_REQUEST_TIMEOUT = 360


class APIError(Exception):
    def __init__(self, code: int, detail: str):
        super().__init__(f"{code} : {detail}")
        self.code, self.detail = code, detail


class TurboaiClient:
    def __init__(self, base_url: str = "http://localhost:8000", api_key: str | None = None, http=None):
        self.api_key = api_key
        self.http = http or httpx.Client(base_url=base_url, timeout=30)

    def _call(self, method: str, path: str, **kw):
        headers = {"X-API-Key": self.api_key} if self.api_key else {}
        r = self.http.request(method, path, headers=headers, **kw)
        if r.status_code not in (200, 201):
            try:
                detail = r.json().get("detail", r.text)
            except ValueError:
                detail = r.text
            raise APIError(r.status_code, detail if isinstance(detail, str) else str(detail))
        return r.json()

    def health(self) -> dict:
        """État de l'API (route publique /health)."""
        r = self.http.get("/health")
        r.raise_for_status()
        return r.json()

    def me(self) -> str:
        return self._call("GET", "/v1/me")["role"]

    def predict(self, unit: int, cycle: int, features: dict) -> dict:
        return self._call("POST", "/v1/predict", json={"unit": unit, "cycle": cycle, "features": features})

    def fleet(self, cycle: int | None = None) -> list:
        return self._call("GET", "/v1/fleet", params={"cycle": cycle} if cycle else None)

    def decide(self, unit: int, cycle: int, decision: str, comment: str = "") -> dict:
        return self._call("POST", "/v1/decisions",
                          json={"unit": unit, "cycle": cycle, "decision": decision, "comment": comment})

    def question(self, question: str) -> dict:
        return self._call("POST", "/v1/question", json={"question": question}, timeout=RAG_REQUEST_TIMEOUT)

    def incident(self, message: str) -> dict:
        return self._call("POST", "/v1/incident", json={"message": message})

    def reindex(self) -> dict:
        return self._call("POST", "/v1/reindex", timeout=180)
