import pydantic

from radiation_survey.schemas.grid_panel import GridPanel


class SeeGridResponse(pydantic.BaseModel):

    data_type: str
    figure_of_merit: float
    unit: str
    panels: list[GridPanel]
    provenance: dict
