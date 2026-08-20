import typing

import pydantic


class PartSurveyRequest(pydantic.BaseModel):

    # Either a catalogue part number, a free-text description, or both.
    part_number: typing.Optional[str] = pydantic.Field(
        default=None, min_length=1, max_length=80
    )
    description: typing.Optional[str] = pydantic.Field(
        default=None, min_length=3, max_length=600
    )
    altitude_km: float = pydantic.Field(gt=0.0)
    inclination_deg: float = pydantic.Field(ge=0.0, le=90.0)
    shielding_mm: float = pydantic.Field(default=4.0, gt=0.0, le=100.0)
    lifetime_years: float = pydantic.Field(default=7.0, gt=0.0, le=99.0)
    # Tier-3 escalation to a local claude session (web search) for unknown parts.
    allow_llm_resolution: bool = False

    @pydantic.model_validator(mode="after")
    def _require_some_identity(self):
        if not self.part_number and not self.description:
            raise ValueError("provide part_number, description, or both")
        return self
