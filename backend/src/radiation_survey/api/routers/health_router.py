"""Liveness and readiness endpoints."""

import fastapi


class HealthRouter:

    def __init__(self, readiness_check):
        """readiness_check: zero-argument callable, True when ready to serve."""
        self._readiness_check = readiness_check
        self.router = fastapi.APIRouter()
        self.router.add_api_route("/healthz", self.healthz, methods=["GET"])
        self.router.add_api_route("/readyz", self.readyz, methods=["GET"])

    def healthz(self) -> dict:
        return {"status": "ok"}

    def readyz(self) -> dict:
        if not self._readiness_check():
            raise fastapi.HTTPException(status_code=503, detail="artifacts not loaded")
        return {"status": "ready"}
