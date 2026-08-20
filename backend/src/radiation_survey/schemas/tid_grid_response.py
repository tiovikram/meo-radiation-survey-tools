import pydantic

from radiation_survey.schemas.grid_panel import GridPanel


class TidGridResponse(pydantic.BaseModel):

    solve_for: str
    unit: str
    display_cap: float
    panels: list[GridPanel]
    provenance: dict
