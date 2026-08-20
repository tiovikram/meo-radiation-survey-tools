"""Dose versus aluminium shielding depth for one orbit cell.

Trapped components are annual rates (rad(Si)/year), kept per species so the
API can report an honest breakdown; the solar proton component is stored on
a solar-active-year duration grid because the ESP model is nonlinear in
mission duration.
"""

import dataclasses

import numpy


@dataclasses.dataclass(frozen=True)
class DoseDepthCurve:

    depths_mm: numpy.ndarray
    electron_annual_rad: numpy.ndarray
    bremsstrahlung_annual_rad: numpy.ndarray
    trapped_proton_annual_rad: numpy.ndarray
    solar_active_years_grid: numpy.ndarray
    solar_mission_rad: numpy.ndarray
    """Shape (len(solar_active_years_grid), len(depths_mm)), rad(Si) per mission."""

    @property
    def trapped_annual_rad(self) -> numpy.ndarray:
        return (
            self.electron_annual_rad
            + self.bremsstrahlung_annual_rad
            + self.trapped_proton_annual_rad
        )
