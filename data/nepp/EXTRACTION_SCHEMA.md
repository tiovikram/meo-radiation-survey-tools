# NEPP test-report extraction schema (v2)

One JSON file per source document → `data/nepp/extracted/<slug>.json`,
`<slug>` = `reference` with `/` → `__` and trailing `.pdf` removed.

A document may describe MANY parts (compendium papers reach 116). Emit one entry
in `parts[]` per distinct part the document reports data for.

> v2 changes (from a 12-document pilot over 210 records): `bound` on SEE records,
> `xs_bound`, TID `failure_mode` and `provenance`, dose-rate ranges, multiple
> quotes per record, explicit `flags`. `weibull`/`bendel`/`fom` are RETAINED —
> corpus-wide scanning finds Weibull in 85 docs, saturation σ in 109, threshold
> LET in 262. The pilot simply drew no heavy-ion cross-section reports.

## Hard rules

1. **Never invent a number.** Not stated → `null`.
2. **Every record carries `source_quotes`** — a list of `{quote, page}`, each
   quote verbatim and ≤500 chars. No quote → you may not report the number.
   Multiple quotes are allowed and expected when a result spans a table row and
   a narrative sentence.
3. **Values are bounded, not points.** Both TID and SEE records carry `bound`:
   - `measured`     — a value was actually measured
   - `at_least`     — passed through this level, test stopped (TID)
   - `failed_at`    — went out of spec at this level (TID)
   - `between`      — passed `value`, failed `failed_at_krad` (TID)
   - `lower_bound`  — "no events up to LET 60" → threshold > 60 (SEE)
   - `upper_bound`  — "upsets seen at LET 37" → threshold < 37 (SEE)
   - `between`      — bracketed by two levels (valid for TID *and* SEE;
                      e.g. an SEB threshold known to lie between two LETs)
   A bound is NOT a measurement. Conflating them is the single worst error here.
4. **Conditions stay separate.** TID tolerance is frequently bias/voltage
   dependent (200 krad at VCC=5V, 60 krad at VCC=15V). One `tid[]` entry per
   distinct condition. Never average, never collapse.
5. **`tid[].provenance` is mandatory** — see below. Vendor heritage numbers and
   dose accumulated incidentally during SEE runs are NOT measured tolerances,
   and merging them into a tolerance table corrupts it silently.
6. **Dose rate when stated** — ELDRS makes it load-bearing. Ranges allowed.
7. Units: TID krad(Si); LET MeV·cm²/mg; cross-sections cm² with `xs_basis`;
   proton energy MeV. Convert, and note the conversion.
8. **Contradictions are data.** If a table and the narrative disagree, record the
   primary value, put the other in `flags`, and set `confidence: "low"`.

## Shape

```json
{
  "document": {
    "reference": "tid/PPM-98-015.pdf", "title": "...", "date": "1998-05-18",
    "document_number": "PPM-98-015", "authors": ["K. Sahu"],
    "test_facility": "Co60 gamma", "modality": "text", "pages": 8
  },
  "parts": [{
    "part_number": "CMP-01", "manufacturer": "Analog Devices",
    "function": "Voltage Comparator", "technology": "Bipolar",
    "lot_date_code": "9729", "sample_size": 8,

    "tid": [{
      "value_krad": 200.0,
      "bound": "at_least",
      "failed_at_krad": null,
      "failure_mode": "parametric",
      "provenance": "measured",
      "condition": "VCC = 5V",
      "dose_rate_rad_s": 0.33,
      "dose_rate_range_rad_s": null,
      "annealing": "25C bias, 240 h",
      "source_quotes": [{"quote": "...", "page": 1}]
    }],

    "see": [{
      "effect": "SEL",
      "bound": "lower_bound",
      "let_threshold_mev_cm2_mg": 60.0,
      "saturated_xs_cm2": null,
      "xs_basis": null,
      "xs_bound": null,
      "weibull": {"l0": null, "w": null, "s": null},
      "limiting_proton_xs_cm2": null,
      "proton_energy_mev": null,
      "bendel": {"a": null, "b": null},
      "fom": null,
      "condition": "125C, VCC=5.5V",
      "source_quotes": [{"quote": "...", "page": 3}]
    }],

    "dd": [{
      "proton_fluence_p_cm2": null, "proton_energy_mev": null,
      "parameter": null, "degradation": null,
      "source_quotes": []
    }],

    "confidence": "high",
    "flags": [],
    "notes": null
  }],
  "extraction": {
    "status": "ok", "warnings": [], "parts_claimed_by_index": 1
  }
}
```

## Field notes

- `effect` ∈ `SEU|SEL|SET|SEFI|SEGR|SEB|SEDR|SEE` — most specific stated.
- `tid[].failure_mode` ∈ `parametric` (drifted out of spec) | `functional`
  (stopped working) | `null`. Parts often report both at different doses —
  separate entries.
- `tid[].provenance` ∈
  - `measured` — this document irradiated these parts and observed this level
  - `quoted_heritage` — a vendor/prior qualification level the doc merely cites
  - `incidental` — dose accumulated during a SEE run, not a TID characterisation
- `xs_bound` ∈ `measured` | `limiting` (`"no events, so σ < X"`).
- `dose_rate_range_rad_s`: `[min, max]` when the doc gives a range; leave
  `dose_rate_rad_s` null in that case.
- `confidence`: `high` = stated plainly in text/table; `medium` = interpretation
  or unit conversion required; `low` = read off a figure, contradicted elsewhere,
  or poor scan quality.
- `flags[]`: free-form strings for anything an auditor must see —
  `"table says 50 krad, narrative says 30 krad"`, `"arithmetic inconsistent"`,
  `"part number differs from index: doc=LMC6464 index=LMC6484"`.
- `status` ∈ `ok` | `no_radiation_data` | `unreadable`. Facility/methodology
  papers reporting no part results are `no_radiation_data` — a correct outcome.

## Multi-part documents (compendia)

Compendium papers present the same device across several result tables (one per
effect, or one per test campaign). **Merge rows referring to the same device into
a single `parts[]` entry**, accumulating its `tid[]`/`see[]`/`dd[]` records —
do not emit one `parts[]` entry per table row. The index's part count for the
document is supplied as `parts_claimed_by_index`; if your merged count differs,
say so in `extraction.warnings` rather than forcing a match.


## v2.1 addendum (from wave-1 feedback)

**Measured cross-sections.** `saturated_xs_cm2` means the value at LET
saturation. A cross-section measured AT a particular LET is a different
quantity — record it in `saturated_xs_cm2` only if the document presents it as
saturated. Otherwise set `xs_at_let_cm2` together with `xs_at_let_mev_cm2_mg`,
leaving `saturated_xs_cm2` null. The Petersen FOM needs the SATURATED value;
conflating the two silently biases every rate it computes.

```json
"xs_at_let_cm2": 1.2e-6,
"xs_at_let_mev_cm2_mg": 37.0,
```

**Figure-only data IS extractable.** Many reports publish cross-section curves
and Weibull fits ONLY as plots. Do not skip them. Read the value off the figure,
set `confidence: "low"`, add a flag such as `"read from Fig. 4, plot only"`, and
quote the figure caption as the `source_quote`. An approximate value carrying an
honest low-confidence label is far more useful than a null — a null is
indistinguishable from "the part was never tested".
Give the axis reading to at most 2 significant figures. Never interpolate
between curves, and never read a value off a log axis you cannot resolve.

**Page numbers.** `page` refers to the PDF page index you read (1-based), not
the printed page number, which frequently differs. Be consistent.


## v2.2 addendum (waves 1-3 feedback)

**Measured proton cross-sections.** `limiting_proton_xs_cm2` means a no-event
limit. A *measured* proton cross-section goes in `proton_xs_cm2` with
`proton_xs_at_energy_mev`. Do not overload the limiting field.

**TID bound `characterised_to`.** Some reports state no specification limits and
declare no pass/fail — they only record parametric drift to some level. That is
neither `at_least` (which asserts a pass) nor `failed_at`. Use
`characterised_to` with the level reached, and describe the drift in `notes`.

**Dose units.** Some reports quote rad(SiO2) or rad(GaAs), not rad(Si). Record
the number as printed and set `dose_unit` (`"rad(Si)"` default). Never convert
silently — a mixed-unit tolerance column is worse than no column.

```json
"value_krad": 100.0, "dose_unit": "rad(SiO2)",
"proton_xs_cm2": 6.65e-16, "proton_xs_at_energy_mev": 63.0,
```


## v2.3 addendum (wave-1 feedback, cont.)

**Neutron displacement damage.** `dd[]` assumed protons. Neutron DDD tests are
common (reactor / FNI sources). Use `neutron_fluence_n_cm2` and
`neutron_energy_mev` (or `"1 MeV equivalent"` in `notes`) rather than forcing the
number into `proton_fluence_p_cm2` or a prose `degradation` string.

**Power-device SEGR/SEB bias.** For power MOSFETs and diodes the result IS the
bias condition — an SOA table of (Vds, Vgs) pairs against LET. Record
`vds_volts` and `vgs_volts` on the see[] record where stated; keep the full
table description in `condition`. One record per distinct bias point.

```json
"neutron_fluence_n_cm2": 4.55e11, "neutron_energy_mev": null,
"vds_volts": 120.0, "vgs_volts": -5.0,
```


## v2.4 addendum

**Electron displacement damage.** Alongside protons and neutrons, `dd[]` must
carry electron exposures (5/17/25 MeV are common). Use
`electron_fluence_e_cm2` and `electron_energy_mev`. Never park a fluence in the
prose `degradation` field because no numeric slot fit — that hides it from every
downstream consumer.

```json
"electron_fluence_e_cm2": 1.0e13, "electron_energy_mev": 17.0,
```

**Quote length** is a guideline (500 chars), not a hard rule. Prefer tight
quotes, but never truncate or paraphrase to fit — a long verbatim table row is
better provenance than a clipped one. Do NOT run bulk rewrites over
`data/nepp/extracted/`: edit only the files for YOUR batch.


## v2.5 addendum

**`xs_bound` gains `greater_than`.** Saturation is often not reached: "σ >
3.6e-5 cm²/device, saturation not observed". That is neither a measurement nor a
no-event limit. Record the value with `xs_bound: "greater_than"`.
Do NOT derive a cross-section from a tabulated zero-event row (a "0.00E+00"
entry) by inverting the fluence — leave it null and note the fluence in `flags`.

**Bias thresholds for SEB/SEGR.** For power devices the swept variable is often
voltage at FIXED LET, so the result is a Vds threshold, not a LET threshold.
Leave `let_threshold_mev_cm2_mg` as the (fixed) test LET and record:

```json
"vds_threshold_volts": 185.0, "vds_threshold_bound": "between",
"vds_last_pass_volts": 180.0, "vds_first_fail_volts": 190.0,
```

Do not put the LET in the threshold field when LET was not the swept variable —
that silently converts a bias result into a nonexistent LET threshold.

**Distributive comparators.** "LETth < 4.4 for 200 MHz, 15.6 for 100 MHz, and
31.2 for 10 MHz" — the "<" distributes across all three. Emit three
`upper_bound` records and flag the alternative reading.


## v2.6 addendum

**`see[].provenance`** — same three values as TID (`measured` /
`quoted_heritage` / `incidental`), and just as load-bearing. Reports routinely
cite a prior campaign ("1e7 Ta ions, no failure [Irom 2007]") alongside their own
results. A cited result is not this document's measurement, and a SEE database
that cannot tell them apart will double-count heritage as independent evidence.

**Saturation must be observed, not inferred.** Do not set `saturated_xs_cm2`
because the text uses the words "limiting cross section" — set it only if the
measured points actually plateau. If the curve is still rising at the highest
LET, or a Weibull sigma_0 fit was reported instead, use `xs_at_let_cm2` (or
`xs_bound: "greater_than"`) and say so in `flags`. Petersen's FOM divides by
L_0.25^2 against a true saturated sigma; a premature saturation value biases
every rate computed from it.

**Mutually exclusive readings.** Where a document supports two incompatible
interpretations of one failure (destructive SEL *or* a TID limit at the same
step), record both, cross-reference them in `flags`, and state in `notes` that
they are alternatives — they must never be counted as two independent findings.


## v2.7 addendum

**Bracketed SEE thresholds get a real upper field.** TID has `failed_at_krad`;
SEE now has `let_threshold_upper_mev_cm2_mg`. For "38 < LETth < 40" set
`bound: "between"`, `let_threshold_mev_cm2_mg: 38`,
`let_threshold_upper_mev_cm2_mg: 40`. Do not strand the upper edge in
`condition` text.

**`bound` qualifies a threshold, not a cross-section.** A record reporting only
a cross-section (no LET or Vds threshold) leaves `bound` null and uses
`xs_bound`. That is correct and expected.

**Dose rate**: a report may legitimately give BOTH a per-step range and a stated
effective rate. Populate both fields when both are stated.

**Derived limiting cross-sections ARE wanted.** For a zero-event run, 1/fluence
is the standard upper limit. Record it in `xs_at_let_cm2` with
`xs_bound: "limiting"`, and flag it as derived-from-fluence with the fluence
quoted. (This overrides the v2.5 note about tabulated `0.00E+00` rows: the
prohibition there is on inventing a value where no fluence is stated.)

**Laser SET tests** have no LET. Leave LET fields null; record pulse energy in
`laser_pulse_energy_pj` and SET amplitude/width in `set_amplitude_volts` /
`set_duration_us` where stated, rather than stranding them in prose.



### Clarification to v2.6 (not a new field)

A **fitted asymptote is not the same as an unsupported claim of saturation**, and
v2.6 was over-strict in lumping them together.

- A *fitted* asymptotic cross-section -- a Weibull `sigma_sat`/`Sigma_asm`, an
  Edmonds fit `A` in `sigma = A*exp(-B/L)`, or a report's stated "limiting cross
  section" backed by a published fit -- DOES belong in `saturated_xs_cm2`, with
  `confidence: "low"` and a flag naming the fit form and noting whether the
  measured points plateau. This is exactly the quantity Petersen's FOM consumes;
  stranding it in `flags[]` makes it invisible to every consumer.
- A bare textual assertion of saturation with no fit and no plateau still does
  NOT go in `saturated_xs_cm2`. Use `xs_at_let_cm2` or `xs_bound: "greater_than"`.

Populate `weibull{l0,w,s}` whenever the report prints those parameters, even if
the curve is a bounding envelope rather than a best fit -- flag which it is.

## SCHEMA FROZEN AT v2.7

No further field additions. Every version bump widens the gap between documents
extracted early and late, and that inconsistency now costs more than the missing
fields do — a dataset where identical documents yield different shapes depending
on when they happened to be processed is worse than one with a few known gaps.

Two known gaps remain, both RECOVERABLE at reduce time and deliberately not
schema changes:

- **Parameter scope.** A TID report typically fails one parameter at a time, so
  `tid[]` entries for one part are per-parameter, not independent tolerances.
  The scope is stated in `condition`. The reducer must group by condition before
  summarising; naive summing double-counts. Keep putting the scope in
  `condition`.
- **Combined DD+TID beams.** A proton run is simultaneously a dose and a
  fluence, so one measurement legitimately appears in both `tid[]` and `dd[]`.
  Flag it (`"same exposure as dd[N]"`) so the reducer can avoid counting it as
  two independent findings.

If you hit something with genuinely no home, put the number in `flags[]` with a
plain description and move on. Do NOT invent fields — an invented field is
invisible to every consumer and to the validator, which is strictly worse than
a flag someone can grep for.

## Reading documents

- `modality: text|sparse` → `pdftotext -layout <path> -`. For long documents read
  page ranges: `pdftotext -layout -f N -l M <path> -`.
- `modality: scanned` → no text layer. Use the Read tool on the ABSOLUTE PDF path
  with `pages` (≤20 per call). **Never rasterize pages to disk** — the machine
  has ~4 GB free and scratch images will fill it.
- `text` document returning near-empty output → fall back to reading it visually.
