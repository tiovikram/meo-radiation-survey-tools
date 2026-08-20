import typing

import pydantic


class SeeGridRequest(pydantic.BaseModel):

    data_type: typing.Literal["proton_xs", "weibull", "on_orbit", "manual_fom"]
    shielding_mm: float = pydantic.Field(default=3.0, ge=2.5, le=60.0)
    # proton_xs
    limiting_proton_xs_cm2: float = pydantic.Field(default=2.9e-11, gt=0.0)
    # weibull (limiting XS cm^2; L0/W in MeV cm^2/mg)
    weibull_limiting_xs_cm2: float = pydantic.Field(default=1.0e-6, gt=0.0)
    weibull_onset_let: float = pydantic.Field(default=1.0, gt=0.0)
    weibull_width: float = pydantic.Field(default=10.0, gt=0.0)
    weibull_shape: float = pydantic.Field(default=1.5, gt=0.0)
    # on_orbit
    on_orbit_events_per_day: float = pydantic.Field(default=1.0e-4, gt=0.0)
    on_orbit_altitude_km: float = pydantic.Field(default=500.0, gt=0.0)
    on_orbit_inclination_deg: float = pydantic.Field(default=51.6, ge=0.0, le=90.0)
    # manual_fom
    manual_fom: float = pydantic.Field(default=1.0e-6, gt=0.0)
