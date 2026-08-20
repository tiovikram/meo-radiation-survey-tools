# Radiation Survey Platform

Rebuilds the [Space Radiation Services simple tools](https://www.spaceradiationservices.com/simple-space-radiation-tools)
as a deployable web application on a real physics chain, as the first layer of a
part + orbit → radiation survivability platform (NASA NEPP parts catalogue and
agentic comparables matching arrive in later phases).

**All five reference tools are implemented:** TID Visualizer (Ax8-ESP), SEE
Visualizer (Petersen 1998 FOM), ATOX Visualizer (NRLMSISE-00), Internal
Charging Visualizer (AE8MAX + Katz-Penfold screening), and TID Relative
Difference (belt-pairing ratios; Ax9 variants await the AFRL engine).

### ATOX Visualizer (`/tools/atox`)

Orbit-averaged atomic oxygen density (NRLMSISE-00 via `pymsis`, averaged
over dwell x local time x season), ram flux (density x orbital velocity),
and material erosion (flux x MISSE erosion yield; default Kapton-H
3.0e-24 cm³/atom), at the reference tool's two scenarios: solar mean
(F10.7 145 / Ap 15) and solar max (250 / 45).

### Internal Charging Visualizer (`/tools/charging`)

Screening-level charging current J(d) = q·Φ_omni(>E_pen(d))/4 from
orbit-averaged AE8MAX electron spectra, with the Katz-Penfold electron
range-energy relation in aluminium; solves minimum shielding for a target
current (NASA-HDBK-4002B 1e-13 A/cm² default) or current behind chosen
shielding. Like the reference tool, explicitly not benchmarked.

### TID Relative Difference (`/tools/tid-compare`)

Log-ratio heatmaps of trapped annual dose between registered belt pairings
at a chosen shielding depth (`ax8_esp` = AE8MAX+AP8MIN vs `ax8min_esp` =
AE8MIN+AP8MAX today; the ESP solar term cancels in the ratio).

### SEE Visualizer (`/tools/see`)

Single event effect rates via Petersen (IEEE TNS 45(6) 1998):
`R = (C_proton + C_heavy_ion) × FOM`, with the FOM from any of four data
types — limiting proton cross-section (`FOM = 4.5e4·σ_PL`, eq. 4), heavy-ion
Weibull parameters (`FOM = σ_HL/L₀.₂₅²`, `L₀.₂₅ = L₀ + W·0.2877^(1/s)`,
eqs. 1–2), an observed on-orbit rate (inverted through the reference orbit's
coefficient), or manual FOM entry. The orbit-dependent rate coefficients are
digitized from the paper's Figures 11–14 (it publishes no table), pinned to
text-exact anchors (GEO heavy-ion 360; 1110 km/63°: 500/74), and stored with
per-value provenance in `data/see/petersen_rate_coefficients.json`. The
proton coefficient is zero above 10 000 km — the paper has no data there
(the reference tool documents the same artifact). Order-of-magnitude soft
error rates only; not for destructive SEE. Validation vs the reference
tool's printed cells (51 cells at σ_PL = 2.9e-11): 92% within ×1.25, 100%
within ×1.5; the GEO offset (0.77×) is our text-exact solar-min coefficient
(360) vs their apparent 90% worst-case (485), documented not fitted.

## Architecture

| Piece | Stack | Role |
|---|---|---|
| `backend/` | FastAPI (slim) + spacepy/IRBEM | AE8/AP8 trapped flux, ESP solar protons, SHIELDOSE-2 dose; serves precomputed grid artifacts |
| `frontend/` | Next.js (App Router, TS) | TID tool UI, SVG heatmaps, validation report; proxies the backend via route handlers |
| `data/` | files (S3-ready) | ESP parameter table, precomputed artifacts, validation fixtures |

The physics chain per orbit cell:
circular-orbit dwell quadrature → McIlwain (B/B₀, L) with the historically
correct field per belt map (Jensen-Cain 1960 for AP8MIN, GSFC 12/66 for
AE8MAX) → orbit-averaged AE8/AP8 spectra → ESP cumulative solar protons
(NASA/TP-1999-209763) with Størmer geomagnetic attenuation → SHIELDOSE-2
dose-depth curves (Si detector, solid aluminium sphere).

Grid artifacts are content-addressed by everything the physics depends on
(model, field epochs, grids, code version) and precomputed offline; the API
solves all three fix-two-solve-one modes by interpolation over cached curves.
Mission duration handling is genuinely nonlinear (ESP is lognormal in
duration) — the lifetime solve bisects `D(T)`, never divides a budget by an
annual rate.

## Running locally (dev, hot reload)

### 1. Backend

```bash
cd backend
python3 -m venv .venv            # once
.venv/bin/pip install -r test-requirements.txt   # once (includes prod deps)

# generate the ESP parameter table (once; writes data/esp/)
.venv/bin/python scripts/build_esp_parameters.py

# precompute grid artifacts (once, ~5 min; writes data/artifacts/)
RADIATION_SURVEY_DATA_URI=file://$(cd .. && pwd)/data \
  .venv/bin/python scripts/precompute_grid_artifacts.py --grid all

# run the API with hot reload
RADIATION_SURVEY_DATA_URI=file://$(cd .. && pwd)/data \
RADIATION_SURVEY_ALLOWED_ORIGINS=http://localhost:3000 \
  .venv/bin/uvicorn radiation_survey.main:app --app-dir src --port 8210 --reload
```

Smoke check: `curl localhost:8210/readyz`, then
`curl -X POST localhost:8210/v1/tid/point -H 'Content-Type: application/json' -d '{"altitude_km":35800,"inclination_deg":0}'`

### 2. Frontend

```bash
cd frontend
npm install                      # once
cp .env.local.example .env.local # once; points at localhost:8210
npm run dev
```

Open http://localhost:3000/tools/tid (the tool) and
http://localhost:3000/validation (cell-by-cell comparison against the
reference tool's published values).

### 3. Tests

```bash
cd backend && .venv/bin/python -m pytest        # 45 tests: physics, stores, solvers, API
cd frontend && npm run build                    # type-checks and builds
```

## Configuration (all runtime, no rebuilds)

| Variable | Where | Meaning |
|---|---|---|
| `RADIATION_SURVEY_DATA_URI` | backend | `file:///path` or `s3://bucket/prefix` — provider picks the store at startup |
| `RADIATION_SURVEY_LOCAL_CACHE` | backend | scratch dir for S3 `ensure_local` downloads (emptyDir on EKS) |
| `RADIATION_SURVEY_ALLOWED_ORIGINS` | backend | comma-separated CORS origins; empty = none (prod path is the Next proxy, where CORS does not apply) |
| `BACKEND_SERVICE_URL` | frontend | backend base URL, read per-request (ConfigMap on EKS) |

Cutting data over to S3: upload `data/` to a bucket, set
`RADIATION_SURVEY_DATA_URI=s3://bucket/prefix`. Native-code file access goes
through `ensure_local` (check-cache → download → checksum → atomic rename),
so pods stay stateless and re-pull after rescheduling.

## Model data and provenance

- **AE8/AP8 + SHIELDOSE-2** — compiled into IRBEM inside the `spacepy` wheel
  (no separate download).
- **ESP** — `data/esp/esp_cumulative_parameters.json`, generated by
  `backend/scripts/build_esp_parameters.py` from NASA/TP-1999-209763
  (PDF in `data/esp/`). Anchor rows are exact inversions of the TP's
  appendix output; intermediate thresholds are monotone interpolations and
  are tagged as such. Swap in the exact table from Xapsos et al. IEEE TNS 47
  (2000) when available.
- **Validation fixtures** — `data/validation/`, transcribed from
  `tool_screenshots/` (SRS TID Visualizer at 100 kRad / 10 yr). Divergence is
  reported on `/validation`, never fitted away.

Every API response carries a `provenance` block naming the belt pairing,
field models, ESP confidence, cutoff model, and SHIELDOSE-2 settings used.

## Validation standings (all tools, vs reference-tool transcriptions)

| Tool | Cells | within ×1.25 | within ×1.5 | within ×2 |
|---|---|---|---|---|
| TID (shielding solve) | 331 | 91.5% | 97.0% | 100% |
| SEE (proton XS) | 84 | 85.7% | 100% | 100% |
| ATOX (density) | 180 | 68.3% | 85.6% | 98.3% |
| Internal Charging (min shielding) | 280 | 86.8% | 96.1% | 99.3% |

Context-free audit agents traced every divergence to a root cause:
charging = the reference's Φ/2 hemispheric current convention (adopted —
conservative and standard for screening; our Φ/4 was textbook one-sided);
SEE = our own mis-digitization of Petersen's proton-flank curves, re-derived
from AP8 itself (`backend/scripts/rederive_see_proton_flank.py`); ATOX = the
reference's solar-mean panel numerically corresponds to effective
F10.7 ≈ 130 despite their documented 145 — we keep the documented value and
record the discrepancy rather than fitting theirs.

## Validation result (Phase 1)

342 cells transcribed from the reference tool (shielding solve, 100 kRad,
10 yr) are compared against ours on `/validation` — directly, with no
adjustment factors.

The comparison caught three real bugs on our side (all fixed, artifacts at
physics version 2):

1. **SHIELDOSE-2 sphere column ×2.** The Fortran documents its third output
   column as "1/2 DOSE AT CENTER OF ALUMINUM SPHERES" (Seltzer's SPHERE
   subroutine returns `D·(1−dlnD/dlnZ)`, half of the full 4π dose); spacepy
   labels it merely "Spherical". Selecting it undoubled halved every dose
   component uniformly — which we first misread as the reference tool
   applying an RDM=2 margin. That hypothesis was wrong; the constant factor
   was ours. Doubling the column moves shielding agreement to a median
   ratio of ~0.93–0.97 against the reference values.
2. **Solar-duration clamp.** `numpy.interp` over the precomputed
   active-year grid silently clamped past 10 active years (~15.7 calendar
   years), under-counting solar dose for long lifetime solves. Solar dose
   is exactly linear in active years under the ESP annual-quantile
   convention, so it is now scaled from the reference row.
3. **B/B₀ convention.** AE8/AP8 lookups require McIlwain's dipole
   `B₀ = 31165.3 nT / L³` (IRBEM's `fly_in_nasa_aeap1` removed the traced
   `Blocal/Bmin` explicitly); using traced Bmin biased AE8 flux low by up
   to ~10% in the SAA.

The reference tool's solar-only Cislunar column also exposed the ESP
duration-scaling correction (annual-quantile-times-T per the software's own
Figs 5.2.1-3/4, not the TP text's sum statistics). The residual cislunar
gap (~×1.4) is consistent with the reference tool counting every mission
year as solar-active versus our TP 7-active-years-per-cycle convention —
documented, not fitted.

## Known modeling differences vs. the reference tool

- SRS reports shielding on a discrete ladder ("shielding values use discrete
  numbers"); our solver is continuous, so sub-step differences are expected.
- Solar-proton geomagnetic attenuation is quiet-time vertical Størmer
  (`Rc = 15.96/L²`); SRS's treatment is unpublished.
- Our Ax8 pairing is AE8MAX + AP8MIN (SPENVIS conservative convention);
  SRS's phase convention is unpublished.
- Solar-proton active-year counting: we follow the TP definition (7 active
  years per 11-year cycle, i.e. ×7/11 per calendar year); the reference
  tool appears to count every mission year as active (cislunar residual).
- Cislunar column and Ax9 variants are later phases.
