"""ASGI entry point: uvicorn radiation_survey.main:app"""

from radiation_survey.composition_root import build_application

app = build_application()
