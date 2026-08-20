import typing

import pydantic


class TidGridRequest(pydantic.BaseModel):

    solve_for: typing.Literal["shielding", "tid", "lifetime"]
    model: str = "ax8_esp"
    target_tid_krad: float = pydantic.Field(default=100.0, gt=0.0, le=100000.0)
    shielding_mm: float = pydantic.Field(default=4.0, gt=0.0, le=100.0)
    lifetime_years: float = pydantic.Field(default=10.0, gt=0.0, le=99.0)
