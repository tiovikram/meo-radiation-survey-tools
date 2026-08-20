"""Dose-depth curves via SHIELDOSE-2 (spacepy.irbempy.Shieldose2).

SHIELDOSE-2 transport is linear in each incident spectrum, so components are
computed independently and summed downstream:

  - trapped electrons (+ bremsstrahlung) fed as annual-averaged differential
    flux with tau = seconds/year  ->  rad(Si)/year
  - trapped protons likewise      ->  rad(Si)/year
  - solar protons fed as mission-cumulative differential fluence with
    tau = 1 (fluence semantics)   ->  rad(Si) per mission, computed on a
    grid of solar-active-year durations because ESP is nonlinear in T.

Explicitly pinned physics choices (recorded in artifact provenance):
detector = silicon, geometry = centre of solid aluminium sphere, nuclear
attenuation option 3 (attenuation with approximate neutron dose), matching
common SPENVIS practice for spacecraft TID budgets.

Geometry column convention (the source of a factor-2 bug found 2026-08-18):
SHIELDOSE-2's third result column is documented in shieldose2.f itself as
"1/2 DOSE AT CENTER OF ALUMINUM SPHERES" -- Seltzer's SPHERE subroutine
returns D_si*(1 - dlnD/dlnZ), half of the full 4-pi sphere dose
2*[D_si - z*dD_si/dz].  spacepy labels the column merely "Spherical" and
does not double it, so the factor of 2 is applied here.
"""

import numpy

from radiation_survey.models.dose_depth_curve import DoseDepthCurve
from radiation_survey.models.particle_spectrum import ParticleSpectrum

SECONDS_PER_YEAR = 365.25 * 24.0 * 3600.0
DETECTOR_SILICON = 3
NUCMETH_ATTENUATION_WITH_NEUTRONS = 3
_GEOMETRY_INDEX_SOLID_SPHERE = 2  # SHIELDOSE-2 column order: semi-inf, slab, sphere
_SPHERE_HALF_DOSE_CORRECTION = 2.0
"""shieldose2.f column 3 is '1/2 DOSE AT CENTER OF ALUMINUM SPHERES'
(comment at the K=3 output block and FORMAT 1350); the full centre-of-sphere
dose SPENVIS reports is twice this column."""
_FLUX_FLOOR = 1e-12
"""SHIELDOSE-2 fits input spectra in log space; a literal zero anywhere in a
spectrum poisons the whole fit to NaN. Flooring at a physically negligible
value keeps the fit well-defined without changing any answer."""


class ShieldoseDoseCalculator:

    def __init__(self, depths_mm: numpy.ndarray, solar_active_years_grid: numpy.ndarray):
        self._depths_mm = numpy.asarray(depths_mm, dtype=numpy.float64)
        self._solar_active_years_grid = numpy.asarray(
            solar_active_years_grid, dtype=numpy.float64
        )

    @property
    def depths_mm(self) -> numpy.ndarray:
        return self._depths_mm.copy()

    @property
    def solar_active_years_grid(self) -> numpy.ndarray:
        return self._solar_active_years_grid.copy()

    def _run(self, electron: ParticleSpectrum, proton: ParticleSpectrum, tau: float) -> dict:
        import spacepy.irbempy

        model = spacepy.irbempy.Shieldose2()
        model.set_shielding(depths=self._depths_mm, units="mm")
        model.set_flux(
            numpy.maximum(electron.differential_flux, _FLUX_FLOOR),
            electron.energy_mev, "e", tau=tau,
        )
        model.set_flux(
            numpy.maximum(proton.differential_flux, _FLUX_FLOOR),
            proton.energy_mev, "p_tr", tau=tau,
        )
        model.set_flux(
            numpy.full_like(proton.energy_mev, _FLUX_FLOOR),
            proton.energy_mev, "p_un", tau=tau,
        )
        model.settings["tau"] = tau
        model.get_dose(detector=DETECTOR_SILICON, nucmeth=NUCMETH_ATTENUATION_WITH_NEUTRONS)
        return model.results

    def _run_solar(self, solar: ParticleSpectrum) -> numpy.ndarray:
        import spacepy.irbempy

        model = spacepy.irbempy.Shieldose2()
        model.set_shielding(depths=self._depths_mm, units="mm")
        e_grid = numpy.array([0.05, 0.1, 1.0, 5.0])
        model.set_flux(numpy.full_like(e_grid, _FLUX_FLOOR), e_grid, "e", tau=1)
        model.set_flux(
            numpy.full_like(solar.energy_mev, _FLUX_FLOOR),
            solar.energy_mev, "p_tr", tau=1,
        )
        model.set_flux(
            numpy.maximum(solar.differential_flux, _FLUX_FLOOR),
            solar.energy_mev, "p_un", tau=1,
        )
        model.settings["tau"] = 1.0
        model.get_dose(detector=DETECTOR_SILICON, nucmeth=NUCMETH_ATTENUATION_WITH_NEUTRONS)
        dose = numpy.asarray(model.results["dose_proton_untrapped"])
        return self._select_geometry(dose)

    def _select_geometry(self, dose: numpy.ndarray) -> numpy.ndarray:
        dose = numpy.asarray(dose)
        if dose.ndim == 2:
            return _SPHERE_HALF_DOSE_CORRECTION * dose[:, _GEOMETRY_INDEX_SOLID_SPHERE]
        return dose

    def curve(
        self,
        electron: ParticleSpectrum,
        trapped_proton: ParticleSpectrum,
        solar_by_duration: list,
    ) -> DoseDepthCurve:
        """solar_by_duration: ParticleSpectrum per solar_active_years_grid entry."""
        if len(solar_by_duration) != len(self._solar_active_years_grid):
            raise ValueError(
                "solar_by_duration must match the configured duration grid"
            )
        results = self._run(electron, trapped_proton, tau=SECONDS_PER_YEAR)
        solar = numpy.vstack(
            [self._run_solar(spectrum) for spectrum in solar_by_duration]
        )
        return DoseDepthCurve(
            depths_mm=self._depths_mm.copy(),
            electron_annual_rad=self._select_geometry(
                numpy.asarray(results["dose_electron"])
            ),
            bremsstrahlung_annual_rad=self._select_geometry(
                numpy.asarray(results["dose_bremsstrahlung"])
            ),
            trapped_proton_annual_rad=self._select_geometry(
                numpy.asarray(results["dose_proton_trapped"])
            ),
            solar_active_years_grid=self._solar_active_years_grid.copy(),
            solar_mission_rad=solar,
        )
