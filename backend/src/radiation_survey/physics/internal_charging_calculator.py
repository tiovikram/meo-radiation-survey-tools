"""Internal charging current behind aluminium shielding.

Simple planar-geometry treatment in the spirit of NASA-HDBK-4002B: the
charging current density at depth d is the charge flux of trapped electrons
energetic enough to penetrate d of aluminium,

    J(d) [A/cm^2] = q_e * Phi_omni(E > E_pen(d)) / 2

where Phi_omni is the orbit-averaged omnidirectional integral electron flux
(AE8).  The factor 1/2 is the hemispheric (double-sided plate) convention:
strictly one-sided planar collection from an isotropic field is Phi/4, but
charging screening tools -- including, demonstrably, the reference tool
this one is validated against -- use Phi/2, and it is the conservative
choice for a go/no-go threshold.  The 2026-08-19 audit showed a constant
x2 in current (never depth- or altitude-dependent) fully separates the two
tools, so the convention is adopted deliberately and recorded here.
E_pen inverts the Katz-Penfold practical range-energy relation for
electrons in aluminium:

    R(E) [g/cm^2] = 0.412 * E^(1.265 - 0.0954 ln E)   (0.01 <= E <= 2.5 MeV)
    R(E)          = 0.530 * E - 0.106                 (E > 2.5 MeV)

This is a screening-level estimate (the reference tool carries the same
"not benchmarked" caveat); detailed dielectric analysis needs transport
codes.
"""

import numpy

from radiation_survey.models.particle_spectrum import ParticleSpectrum

_ELECTRON_CHARGE_C = 1.602176634e-19
_ALUMINIUM_DENSITY_G_CM3 = 2.699
_OMNI_TO_PLANAR = 0.5  # hemispheric convention; see module docstring


def katz_penfold_range_g_cm2(energy_mev: numpy.ndarray) -> numpy.ndarray:
    energy = numpy.asarray(energy_mev, dtype=numpy.float64)
    low = 0.412 * energy ** (1.265 - 0.0954 * numpy.log(energy))
    high = 0.530 * energy - 0.106
    return numpy.where(energy <= 2.5, low, high)


class InternalChargingCalculator:

    def __init__(self, depths_mm: numpy.ndarray):
        self._depths_mm = numpy.asarray(depths_mm, dtype=numpy.float64)
        # Invert range->energy once on a dense grid (monotone).
        energy_grid = numpy.logspace(numpy.log10(0.01), numpy.log10(10.0), 600)
        range_grid = katz_penfold_range_g_cm2(energy_grid)
        depth_g_cm2 = self._depths_mm / 10.0 * _ALUMINIUM_DENSITY_G_CM3
        self._penetration_energy_mev = numpy.interp(
            depth_g_cm2, range_grid, energy_grid
        )

    @property
    def depths_mm(self) -> numpy.ndarray:
        return self._depths_mm.copy()

    def current_curve_a_cm2(self, electron_spectrum: ParticleSpectrum) -> numpy.ndarray:
        """J(d) for each configured depth, from a differential spectrum
        [cm^-2 s^-1 MeV^-1]."""
        energies = electron_spectrum.energy_mev
        differential = numpy.maximum(electron_spectrum.differential_flux, 0.0)
        currents = numpy.empty_like(self._depths_mm)
        for index, threshold in enumerate(self._penetration_energy_mev):
            mask = energies >= threshold
            if not numpy.any(mask):
                currents[index] = 0.0
                continue
            # integral flux above threshold, including the partial first bin
            grid = numpy.concatenate([[threshold], energies[mask]])
            flux = numpy.concatenate(
                [[numpy.interp(threshold, energies, differential)], differential[mask]]
            )
            integral = numpy.trapezoid(flux, grid)
            currents[index] = _ELECTRON_CHARGE_C * integral * _OMNI_TO_PLANAR
        return currents
