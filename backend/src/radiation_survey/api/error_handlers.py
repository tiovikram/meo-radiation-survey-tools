"""Central translation of domain exceptions to HTTP responses.

Distinct failures get distinct status codes rather than a blanket 400:
  - unknown model / solve mode          -> 404 (the resource does not exist)
  - orbit outside the model's domain    -> 422 (understood, not computable)
  - artifact not precomputed            -> 409 (server state conflict: the
                                          deployment is missing its artifacts,
                                          the request itself is fine)
  - missing/corrupt data files          -> 503 (server cannot serve until its
                                          data dependency is restored)
"""

import fastapi
import fastapi.responses

from radiation_survey.errors import (
    ArtifactNotFoundError,
    DataFileMissingError,
    DataIntegrityError,
    ModelNotFoundError,
    OrbitOutsideModelDomainError,
    SolveTargetUnreachableError,
)

_STATUS_BY_ERROR = [
    (ModelNotFoundError, 404),
    (OrbitOutsideModelDomainError, 422),
    (ArtifactNotFoundError, 409),
    (SolveTargetUnreachableError, 422),
    (DataFileMissingError, 503),
    (DataIntegrityError, 503),
]


def register_error_handlers(app: fastapi.FastAPI) -> None:
    for error_type, status_code in _STATUS_BY_ERROR:

        def handler(request, exc, status_code=status_code):
            return fastapi.responses.JSONResponse(
                status_code=status_code,
                content={"error": type(exc).__name__, "detail": str(exc)},
            )

        app.add_exception_handler(error_type, handler)
