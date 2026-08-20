"""Synthetic DoseDepthCurve with known analytic behaviour for solver tests."""

import numpy as np

from radiation_survey.models.dose_depth_curve import DoseDepthCurve


def exponential_curve(
    annual_at_surface_rad: float = 1.0e5,
    decay_per_mm: float = 0.8,
    solar_scale_rad: float = 2.0e4,
) -> DoseDepthCurve:
    """Trapped dose decays exp(-decay*depth); solar is linear in active
    years, matching the ESP annual-quantile-times-T convention the
    evaluator relies on."""
    depths = np.logspace(np.log10(0.05), np.log10(60.0), 40)
    trapped = annual_at_surface_rad * np.exp(-decay_per_mm * depths)
    active_years = np.array([0.5, 1, 2, 3, 4, 5, 6, 7, 8, 10], dtype=float)
    solar = active_years[:, None] * solar_scale_rad * np.exp(-decay_per_mm * depths)[None, :]
    return DoseDepthCurve(
        depths_mm=depths,
        electron_annual_rad=trapped * 0.6,
        bremsstrahlung_annual_rad=trapped * 0.1,
        trapped_proton_annual_rad=trapped * 0.3,
        solar_active_years_grid=active_years,
        solar_mission_rad=solar,
    )
