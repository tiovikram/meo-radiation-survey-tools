import pydantic


class TidPointResponse(pydantic.BaseModel):

    altitude_km: float
    inclination_deg: float
    shielding_mm: float
    lifetime_years: float
    electron_krad: float
    bremsstrahlung_krad: float
    trapped_proton_krad: float
    solar_proton_krad: float
    total_krad: float
    provenance: dict
