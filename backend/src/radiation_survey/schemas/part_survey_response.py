import typing

import pydantic


class PartSurveyResponse(pydantic.BaseModel):
    """Loosely-typed on purpose: the joined answer nests part records whose
    shape is governed by the NEPP extraction schema, not by this API."""

    resolution: dict
    part: typing.Optional[dict] = None
    comparables: list = []
    tid: typing.Optional[dict] = None
    see: typing.Optional[dict] = None
    provenance: dict = {}
