"""Builds the ESP cumulative solar proton model parameter table.

Reconstructs 1-active-year lognormal parameters (mu_1, sigma_1) per integral
energy threshold for the ESP cumulative fluence model of NASA/TP-1999-209763
(Xapsos et al., 1999), from exactly published sources:

  1. Appendix Figure 2 of the TP prints the model's own output for a
     2-active-year mission at confidence levels 80/85/90/95/99% for
     E > 1, 3, 5, 275 and 300 MeV.  Regressing ln(fluence) on the standard
     normal quantile recovers (mu_2, sigma_2) exactly (max residual < 0.3%).

     Duration convention: the ESP software's published output (TP Figures
     5.2.1-3 and 5.2.1-4) grows essentially linearly in T at fixed
     confidence -- the annual-quantile-times-T convention (mu_T = mu_1 +
     ln T, sigma_T = sigma_1) -- rather than the sum-statistics scaling the
     TP text describes in eqs (6)-(7), which would grow only ~4.4x from 1
     to 7 active years at 95%.  The reference tool's cislunar lifetimes
     confirm the linear convention.  T=2 anchors therefore invert as
     mu_1 = mu_2 - ln 2, sigma_1 = sigma_2.

  2. Section 4.1 of the TP publishes the truncated power law event
     distribution for E > 30 MeV (N_tot = 4.41 events/active-year, b = 0.36,
     phi_min = 3.0e6, phi_max = 1.32e10 cm^-2).  The compound Poisson
     moments (mean = N_tot*E[phi], variance = N_tot*E[phi^2]) matched to a
     lognormal give the annual distribution directly -- the sixth anchor.

  3. Thresholds without an anchor are monotone-PCHIP interpolated in ln(E)
     between anchors, at the 19 thresholds of SPENVIS Table 1 (which
     publishes phi_min/phi_max for >1 to >100 MeV).

Every row of the output is tagged "anchor" or "interpolated".  If the exact
Const.dat table from the ESP software (or Xapsos et al., IEEE TNS 47, 2000)
becomes available, regenerate this file from it and delete the interpolation.

Usage:  python scripts/build_esp_parameters.py  (writes data/esp/esp_cumulative_parameters.json)
"""

import json
import pathlib
import statistics

import numpy as np
import scipy.interpolate

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
OUTPUT_PATH = REPO_ROOT / "data" / "esp" / "esp_cumulative_parameters.json"

CONFIDENCE_LEVELS = np.array([0.80, 0.85, 0.90, 0.95, 0.99])

# NASA/TP-1999-209763 Appendix Figure 2: cumulative fluence (cm^-2),
# mission 1998-1999 (2 solar active years), general confidence level table.
APPENDIX_T2_FLUENCES = {
    1.0: [2.44e11, 2.89e11, 3.56e11, 4.85e11, 8.68e11],
    3.0: [8.62e10, 1.02e11, 1.27e11, 1.74e11, 3.17e11],
    5.0: [5.09e10, 6.16e10, 7.82e10, 1.11e11, 2.16e11],
    275.0: [2.03e7, 3.02e7, 4.97e7, 1.04e8, 4.19e8],
    300.0: [1.59e7, 2.37e7, 3.91e7, 8.20e7, 3.29e8],
}

# NASA/TP-1999-209763 section 4.1 (E > 30 MeV event distribution).
E30_N_TOT = 4.41
E30_B = 0.36
E30_PHI_MIN = 3.0e6
E30_PHI_MAX = 1.32e10

# SPENVIS help table 1 thresholds (phi bounds published for >1 to >100 MeV),
# extended with the two appendix-anchored GOES-extrapolation energies.
OUTPUT_THRESHOLDS_MEV = [
    1.0, 3.0, 5.0, 7.0, 10.0, 15.0, 20.0, 25.0, 30.0, 35.0, 40.0, 45.0,
    50.0, 55.0, 60.0, 70.0, 80.0, 90.0, 100.0, 150.0, 200.0, 275.0, 300.0,
]


def lognormal_params_from_quantiles(fluences):
    """Least-squares (mu, sigma) of ln(fluence) against normal quantiles."""
    z = np.array([statistics.NormalDist().inv_cdf(c) for c in CONFIDENCE_LEVELS])
    design = np.vstack([np.ones_like(z), z]).T
    (mu, sigma), _, _, _ = np.linalg.lstsq(design, np.log(fluences), rcond=None)
    fitted = np.exp(mu + sigma * z)
    max_residual = float(np.max(np.abs(fitted / np.array(fluences) - 1.0)))
    return float(mu), float(sigma), max_residual


def one_year_params_from_t_year(mu_t, sigma_t, t_years):
    """Annual-quantile convention (matches the ESP software's output):
    the T-year fluence at confidence C is T times the annual C-quantile,
    so mu_1 = mu_T - ln(T) and sigma_1 = sigma_T."""
    return float(mu_t - np.log(t_years)), float(sigma_t)


def truncated_power_law_moment(order, b, phi_min, phi_max):
    """E[phi^order] of the TP equation (2) event-size distribution."""
    norm = phi_min**-b - phi_max**-b
    return b / norm * (phi_max ** (order - b) - phi_min ** (order - b)) / (order - b)


def e30_anchor():
    """Compound Poisson moments -> lognormal, per TP section 4.3 / eqs (6)-(7)."""
    mean_1 = E30_N_TOT * truncated_power_law_moment(1, E30_B, E30_PHI_MIN, E30_PHI_MAX)
    variance_1 = E30_N_TOT * truncated_power_law_moment(2, E30_B, E30_PHI_MIN, E30_PHI_MAX)
    relative_variance_1 = variance_1 / mean_1**2
    sigma_1 = float(np.sqrt(np.log(1.0 + relative_variance_1)))
    mu_1 = float(np.log(mean_1) - sigma_1**2 / 2.0)
    return mu_1, sigma_1


def main():
    anchors = {}
    residual_report = {}
    for energy, fluences in APPENDIX_T2_FLUENCES.items():
        mu_2, sigma_2, max_residual = lognormal_params_from_quantiles(fluences)
        anchors[energy] = one_year_params_from_t_year(mu_2, sigma_2, t_years=2.0)
        residual_report[energy] = max_residual
    anchors[30.0] = e30_anchor()

    anchor_energies = np.array(sorted(anchors))
    mu_anchors = np.array([anchors[e][0] for e in anchor_energies])
    sigma_anchors = np.array([anchors[e][1] for e in anchor_energies])

    mu_interp = scipy.interpolate.PchipInterpolator(np.log(anchor_energies), mu_anchors)
    sigma_interp = scipy.interpolate.PchipInterpolator(np.log(anchor_energies), sigma_anchors)

    rows = []
    for energy in OUTPUT_THRESHOLDS_MEV:
        is_anchor = energy in anchors
        if is_anchor:
            mu_1, sigma_1 = anchors[energy]
        else:
            mu_1 = float(mu_interp(np.log(energy)))
            sigma_1 = float(sigma_interp(np.log(energy)))
        rows.append(
            {
                "energy_threshold_mev": energy,
                "mu_1yr": mu_1,
                "sigma_1yr": sigma_1,
                "source": "anchor" if is_anchor else "interpolated",
            }
        )

    document = {
        "model": "ESP cumulative solar proton fluence (NASA/TP-1999-209763)",
        "description": (
            "1-solar-active-year lognormal parameters of ln(integral fluence). "
            "Fluence(>E; T active years, confidence C) = "
            "exp(mu_1 + ln(T) + sigma_1 * z_C) -- annual-quantile-times-T, "
            "the convention the ESP software's published output follows "
            "(TP Figs 5.2.1-3/4 grow linearly in T at fixed confidence)."
        ),
        "duration_convention": "annual_quantile_times_T",
        "provenance": {
            "appendix_anchor_energies_mev": sorted(APPENDIX_T2_FLUENCES),
            "appendix_max_lognormal_residual": residual_report,
            "e30_event_distribution": {
                "n_tot_per_active_year": E30_N_TOT,
                "b": E30_B,
                "phi_min_cm2": E30_PHI_MIN,
                "phi_max_cm2": E30_PHI_MAX,
            },
            "interpolation": "monotone PCHIP in ln(E) between anchors",
            "caveat": (
                "Non-anchor rows are reconstructions, not published values. "
                "Replace with the ESP Const.dat / Xapsos IEEE TNS 47 (2000) "
                "table when available."
            ),
        },
        "active_years_per_11yr_cycle": 7.0,
        "rows": rows,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(document, indent=2))
    print(f"wrote {OUTPUT_PATH}")
    for row in rows:
        print(
            f"  E>{row['energy_threshold_mev']:>5.0f} MeV  mu1={row['mu_1yr']:7.3f}"
            f"  sigma1={row['sigma_1yr']:5.3f}  [{row['source']}]"
        )


if __name__ == "__main__":
    main()
