import pydantic


class TidPointRequest(pydantic.BaseModel):

    model: str = "ax8_esp"
    altitude_km: float = pydantic.Field(gt=0.0)
    inclination_deg: float = pydantic.Field(ge=0.0, le=90.0)
    shielding_mm: float = pydantic.Field(default=4.0, gt=0.0, le=100.0)
    lifetime_years: float = pydantic.Field(default=10.0, gt=0.0, le=99.0)
