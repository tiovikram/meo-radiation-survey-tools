"""Re-derives the SEE proton rate-coefficient flank (3000-10000 km at
0/30/60 deg) from AP8 itself.

The 2026-08-19 audit showed the original figure reading of Petersen's
Figs 11/12 was too high on the low-inclination falling flank: the implied
equatorial-to-polar coefficient ratios (up to 15.6) are physically
impossible for an AP8-derived quantity (AP8 gives ~5-6.5 at every energy
threshold), while the text-anchored 90-degree column is consistent between
tools.  This script keeps the anchored 90-degree column and re-derives the
0/30/60 columns from the orbit-averaged AP8MIN integral flux ratio at the
effective >45 MeV threshold the 90-degree column itself exhibits --
deriving from Petersen's own source model, not fitting the reference tool.
"""

import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from radiation_survey.models.orbit_cell import OrbitCell
from radiation_survey.physics.circular_orbit_sampler import CircularOrbitSampler
from radiation_survey.physics.magnetic_coordinate_calculator import MagneticCoordinateCalculator
from radiation_survey.physics.trapped_flux_calculator import TrappedFluxCalculator

TABLE = pathlib.Path(__file__).resolve().parent.parent.parent / "data" / "see" / "petersen_rate_coefficients.json"
FLANK_ALTS = [3000.0, 4000.0, 5000.0, 6000.0, 7000.0, 8000.0, 9000.0, 10000.0]
THRESHOLD_MEV = 45.0


def orbit_integral_flux(alt, inc, sampler, coords_calc, flux_calc, energies):
    samples = sampler.sample(OrbitCell(alt, inc))
    coords = coords_calc.calculate(samples)
    spectrum = flux_calc.calculate("AP8MIN", coords)
    mask = energies >= THRESHOLD_MEV
    return float(np.trapezoid(spectrum.differential_flux[mask], energies[mask]))


def main():
    document = json.loads(TABLE.read_text())
    alts = document["altitudes_km"]
    incs = document["inclinations_deg"]  # [0, 30, 60, 90]
    proton = document["proton_coefficient"]

    energies = np.logspace(np.log10(0.1), np.log10(400.0), 96)
    sampler = CircularOrbitSampler(48, 24)
    coords_calc = MagneticCoordinateCalculator("JC")
    flux_calc = TrappedFluxCalculator({"e": np.logspace(-1, 0, 4), "p": energies})

    print(f"{'alt':>6} {'r(0/90)':>8} {'r(30/90)':>8} {'r(60/90)':>8}   new row (C_p90 anchored)")
    for alt in FLANK_ALTS:
        fluxes = {
            inc: orbit_integral_flux(alt, inc, sampler, coords_calc, flux_calc, energies)
            for inc in (0.0, 30.0, 60.0, 90.0)
        }
        row_index = alts.index(alt)
        c90 = proton[row_index][3]
        new_row = [
            round(c90 * fluxes[0.0] / fluxes[90.0], 1),
            round(c90 * fluxes[30.0] / fluxes[90.0], 1),
            round(c90 * fluxes[60.0] / fluxes[90.0], 1),
            c90,
        ]
        print(
            f"{alt:6.0f} {fluxes[0.0]/fluxes[90.0]:8.2f} {fluxes[30.0]/fluxes[90.0]:8.2f} "
            f"{fluxes[60.0]/fluxes[90.0]:8.2f}   {new_row}"
        )
        proton[row_index] = new_row

    document["sources"]["proton_coefficient"] += (
        " 2026-08-19 re-derivation: rows 3000-10000 km at 0/30/60 deg rebuilt as "
        "the anchored 90-deg value times the orbit-averaged AP8MIN >45 MeV "
        "integral-flux ratio (Petersen's source model); the original figure "
        "reading implied equatorial/polar ratios up to 15.6, impossible under AP8 (~5-6.5)."
    )
    TABLE.write_text(json.dumps(document, indent=2))
    print("table updated")


if __name__ == "__main__":
    main()
