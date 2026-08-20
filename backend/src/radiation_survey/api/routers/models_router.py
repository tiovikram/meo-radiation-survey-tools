"""Model catalogue endpoint: what is available and where it came from."""

import fastapi


class ModelsRouter:

    def __init__(self, catalogue: dict):
        self._catalogue = catalogue
        self.router = fastapi.APIRouter()
        self.router.add_api_route("/v1/models", self.models, methods=["GET"])

    def models(self) -> dict:
        return self._catalogue
