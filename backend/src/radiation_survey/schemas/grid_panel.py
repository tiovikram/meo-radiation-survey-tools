import pydantic


class GridPanel(pydantic.BaseModel):

    name: str
    altitudes_km: list[float]
    inclinations_deg: list[float]
    values: list[list[float]]
    """Rows ordered by inclinations_deg, columns by altitudes_km."""
