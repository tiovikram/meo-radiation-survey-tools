"""ESP cumulative solar proton fluence (NASA/TP-1999-209763, Xapsos et al.).

Integral fluence above threshold E for a mission spanning T solar active
years at confidence C follows the annual-quantile-times-T convention:

    Phi(>E; T, C) = T * exp(mu_1(E) + sigma_1(E) * z_C)

Why this and not the sum-statistics scaling of TP equations (6)-(7): the
ESP software's own published output (TP Figures 5.2.1-3 and 5.2.1-4) grows
essentially linearly with duration at fixed confidence -- e.g. the >30 MeV
95% curve rises ~7x from 1 to 7 active years, where sum statistics predict
~4.4x -- and the reference tool's solar-only (cislunar) lifetimes match the
linear convention.  The (mu_1, sigma_1) table is loaded from the data store
(built by scripts/build_esp_parameters.py, provenance and the convention
recorded inside the file).

Active-year counting follows the TP convention of 7 active years per 11-year
cycle; a generic mission (unknown launch phase) accrues 7/11 active years
per calendar year.
"""

import json
import statistics

import numpy

from radiation_survey.models.particle_spectrum import ParticleSpectrum

ACTIVE_YEARS_PER_CALENDAR_YEAR = 7.0 / 11.0


class SolarProtonFluenceCalculator:

    def __init__(self, parameter_table_bytes: bytes):
        document = json.loads(parameter_table_bytes)
        rows = document["rows"]
        self._thresholds_mev = numpy.array([r["energy_threshold_mev"] for r in rows])
        self._mu_1yr = numpy.array([r["mu_1yr"] for r in rows])
        self._sigma_1yr = numpy.array([r["sigma_1yr"] for r in rows])
        self.provenance = document["provenance"]

    @staticmethod
    def active_years(mission_years: float) -> float:
        return mission_years * ACTIVE_YEARS_PER_CALENDAR_YEAR

    def integral_fluence(self, active_years: float, confidence: float) -> ParticleSpectrum:
        """Integral fluence [cm^-2] above each tabulated threshold."""
        if active_years <= 0.0:
            return ParticleSpectrum(
                energy_mev=self._thresholds_mev.copy(),
                differential_flux=numpy.zeros_like(self._thresholds_mev),
            )
        z = statistics.NormalDist().inv_cdf(confidence)
        fluence = active_years * numpy.exp(self._mu_1yr + self._sigma_1yr * z)
        return ParticleSpectrum(
            energy_mev=self._thresholds_mev.copy(), differential_flux=fluence
        )

    def differential_fluence(
        self, active_years: float, confidence: float, energy_grid_mev: numpy.ndarray
    ) -> ParticleSpectrum:
        """Differential fluence [cm^-2 MeV^-1] on ``energy_grid_mev``.

        The integral spectrum is interpolated log-log onto a dense grid and
        differentiated; beyond the last tabulated threshold the final log-log
        slope is extrapolated (the contribution behind mm-class shielding is
        negligible there).
        """
        integral = self.integral_fluence(active_years, confidence)
        log_e = numpy.log(integral.energy_mev)
        log_phi = numpy.log(integral.differential_flux)
        tail_slope = (log_phi[-1] - log_phi[-2]) / (log_e[-1] - log_e[-2])

        def log_integral_at(log_energy):
            inside = numpy.interp(log_energy, log_e, log_phi)
            beyond = log_phi[-1] + tail_slope * (log_energy - log_e[-1])
            return numpy.where(log_energy <= log_e[-1], inside, beyond)

        grid = numpy.asarray(energy_grid_mev, dtype=numpy.float64)
        log_grid = numpy.log(grid)
        phi = numpy.exp(log_integral_at(log_grid))
        # d(Phi)/dE from the log-log representation: dPhi/dE = Phi * dlnPhi/dlnE / E
        dlog = numpy.gradient(numpy.log(phi), log_grid)
        differential = -phi * dlog / grid
        differential = numpy.maximum(differential, 0.0)
        below = grid < self._thresholds_mev[0]
        differential[below] = 0.0
        return ParticleSpectrum(energy_mev=grid, differential_flux=differential)
