"""Evaluates one orbit cell to its dose-depth curve (the Ax8-ESP chain).

Chain per cell:
  orbit dwell samples -> magnetic coordinates (two traces: Jensen-Cain 1960
  for AP8MIN, GSFC 12/66 for AE8MAX) -> orbit-averaged AE8/AP8 spectra ->
  ESP solar proton fluences with Stormer geomagnetic attenuation ->
  SHIELDOSE-2 dose-depth curves.

The belt pairing is injected: the canonical conservative SPENVIS default is
AE8MAX electrons (GSFC 12/66 trace) with AP8MIN protons (Jensen-Cain
trace); the solar-minimum-phase pairing AE8MIN + AP8MAX (both GSFC) serves
the model-comparison tool.
"""

from radiation_survey.models.dose_depth_curve import DoseDepthCurve
from radiation_survey.models.orbit_cell import OrbitCell
from radiation_survey.models.particle_spectrum import ParticleSpectrum
from radiation_survey.physics.circular_orbit_sampler import CircularOrbitSampler
from radiation_survey.physics.geomagnetic_cutoff_calculator import GeomagneticCutoffCalculator
from radiation_survey.physics.magnetic_coordinate_calculator import MagneticCoordinateCalculator
from radiation_survey.physics.shieldose_dose_calculator import ShieldoseDoseCalculator
from radiation_survey.physics.solar_proton_fluence_calculator import SolarProtonFluenceCalculator
from radiation_survey.physics.trapped_flux_calculator import TrappedFluxCalculator


class DoseCellEvaluator:

    def __init__(
        self,
        sampler: CircularOrbitSampler,
        electron_coordinates: MagneticCoordinateCalculator,
        proton_coordinates: MagneticCoordinateCalculator,
        trapped_flux: TrappedFluxCalculator,
        solar_fluence: SolarProtonFluenceCalculator,
        cutoff: GeomagneticCutoffCalculator,
        dose: ShieldoseDoseCalculator,
        solar_confidence: float,
        electron_model: str,
        proton_model: str,
    ):
        self._sampler = sampler
        self._electron_coordinates = electron_coordinates
        self._proton_coordinates = proton_coordinates
        self._trapped_flux = trapped_flux
        self._solar_fluence = solar_fluence
        self._cutoff = cutoff
        self._dose = dose
        self._solar_confidence = solar_confidence
        self._electron_model = electron_model
        self._proton_model = proton_model

    def evaluate(self, cell: OrbitCell) -> DoseDepthCurve:
        samples = self._sampler.sample(cell)
        electron_coords = self._electron_coordinates.calculate(samples)
        proton_coords = self._proton_coordinates.calculate(samples)

        electron_spectrum = self._trapped_flux.calculate(
            self._electron_model, electron_coords
        )
        proton_spectrum = self._trapped_flux.calculate(
            self._proton_model, proton_coords
        )

        solar_by_duration = []
        for active_years in self._dose.solar_active_years_grid:
            free_space = self._solar_fluence.differential_fluence(
                active_years, self._solar_confidence, proton_spectrum.energy_mev
            )
            exposure = self._cutoff.exposure_factors(
                electron_coords, free_space.energy_mev
            )
            solar_by_duration.append(
                ParticleSpectrum(
                    energy_mev=free_space.energy_mev,
                    differential_flux=free_space.differential_flux * exposure,
                )
            )

        return self._dose.curve(electron_spectrum, proton_spectrum, solar_by_duration)
