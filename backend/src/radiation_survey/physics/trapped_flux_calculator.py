"""Orbit-averaged AE8/AP8 trapped particle spectra.

Calls IRBEM's ``get_ae8_ap8_flux`` directly (through the library spacepy
loads) instead of ``spacepy.irbempy.get_AEP8`` because the wrapper evaluates
one energy at one point per call (~70 ms); the library itself accepts arrays
of (B/B0, L) points and up to NENE_MAX energies per call, which turns an
orbit average into a handful of cheap TRARA table lookups.

Array layouts are built to the Fortran convention the library expects:
energy is (2, nene_max) Fortran order and flux is (ntime_max, nene_max)
Fortran order, allocated here as C arrays with the axes swapped.

Model codes (IRBEM): 1=AE8MIN, 2=AE8MAX, 3=AP8MIN, 4=AP8MAX.
Fluxes are omnidirectional differential [cm^-2 s^-1 MeV^-1].
"""

import ctypes

import numpy

from radiation_survey.models.magnetic_coordinates import MagneticCoordinates
from radiation_survey.models.particle_spectrum import ParticleSpectrum

MODEL_CODES = {"AE8MIN": 1, "AE8MAX": 2, "AP8MIN": 3, "AP8MAX": 4}
_WHATF_DIFFERENTIAL = 1


class TrappedFluxCalculator:

    def __init__(self, energy_grids_mev: dict):
        """energy_grids_mev: {'e': ndarray, 'p': ndarray} of energies in MeV."""
        self._energy_grids_mev = energy_grids_mev

    def calculate(self, model: str, coordinates: MagneticCoordinates) -> ParticleSpectrum:
        import spacepy.irbempy

        if model not in MODEL_CODES:
            raise ValueError(f"model must be one of {sorted(MODEL_CODES)}")
        energies = self._energy_grids_mev["e" if model.startswith("AE8") else "p"]

        dummy_omni = {
            key: [0, 0]
            for key in (
                "Kp", "Dst", "dens", "velo", "Pdyn", "ByIMF", "BzIMF",
                "G1", "G2", "G3", "W1", "W2", "W3", "W4", "W5", "W6",
            )
        }
        prep = spacepy.irbempy.prep_irbem(omnivals=dummy_omni)
        nene_max = prep["nalp_max"]
        ntime_max = prep["ntime_max"]
        badval = prep["badval"]
        real8 = ctypes.c_double
        int4 = ctypes.c_int32

        points_l = numpy.asarray(coordinates.mcilwain_l, dtype=numpy.float64)
        points_b = numpy.asarray(coordinates.b_over_b0, dtype=numpy.float64)
        weights = numpy.asarray(coordinates.weight, dtype=numpy.float64)
        valid = numpy.isfinite(points_l) & numpy.isfinite(points_b)
        points_l, points_b, weights = points_l[valid], points_b[valid], weights[valid]
        weights = weights / weights.sum()

        averaged = numpy.zeros(len(energies))
        for energy_start in range(0, len(energies), nene_max):
            energy_chunk = energies[energy_start : energy_start + nene_max]
            for point_start in range(0, len(points_l), ntime_max):
                b_chunk = points_b[point_start : point_start + ntime_max]
                l_chunk = points_l[point_start : point_start + ntime_max]
                w_chunk = weights[point_start : point_start + ntime_max]

                # Fortran (2, nene_max) == C (nene_max, 2)
                energy_array = numpy.zeros((nene_max, 2))
                energy_array[: len(energy_chunk), 0] = energy_chunk
                b_array = numpy.zeros(ntime_max)
                b_array[: len(b_chunk)] = b_chunk
                l_array = numpy.zeros(ntime_max)
                l_array[: len(l_chunk)] = l_chunk
                # Fortran (ntime_max, nene_max) == C (nene_max, ntime_max)
                flux = numpy.empty((nene_max, ntime_max))

                spacepy.irbempy.irbemlib.get_ae8_ap8_flux(
                    int4(len(b_chunk)),
                    int4(MODEL_CODES[model]),
                    int4(_WHATF_DIFFERENTIAL),
                    int4(len(energy_chunk)),
                    energy_array.ctypes.data_as(ctypes.POINTER((real8 * 2) * nene_max)),
                    b_array.ctypes.data_as(ctypes.POINTER(real8 * ntime_max)),
                    l_array.ctypes.data_as(ctypes.POINTER(real8 * ntime_max)),
                    flux.ctypes.data_as(ctypes.POINTER((real8 * ntime_max) * nene_max)),
                )

                chunk_flux = flux[: len(energy_chunk), : len(b_chunk)]
                chunk_flux = numpy.where(
                    numpy.isclose(chunk_flux, badval) | (chunk_flux < 0.0),
                    0.0,
                    chunk_flux,
                )
                averaged[energy_start : energy_start + len(energy_chunk)] += (
                    chunk_flux @ w_chunk
                )

        return ParticleSpectrum(energy_mev=energies.copy(), differential_flux=averaged)
