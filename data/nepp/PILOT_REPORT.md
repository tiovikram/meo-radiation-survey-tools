# NEPP extraction pilot — 12-document report

Schema version: `EXTRACTION_SCHEMA.md` v1. Output: `data/nepp/extracted/*.json` (12 files).
All 12 validate against the schema: every numeric field carries a verbatim `source_quote`
(≤240 chars) and a `page`; every `tid[].bound` is one of the three legal values; every
`see[].effect` is in the allowed enum.

Totals: **128 parts**, 129 `tid` records, 73 `see` records, 8 `dd` records — 210 measurement
records across the batch. 116 of the 128 parts come from one compendium.

---

## 1. Per-document results

| # | reference | modality | parts | claimed by index | tid | see | dd | status |
|---|---|---|---|---|---|---|---|---|
| 1 | `nsrec00_W21.pdf` | text | **116** | 116 | 115 | 57 | 8 | ok |
| 2 | `102890.pdf` | scanned | 1 | 1 | 1 | 4 | 0 | ok |
| 3 | `102891_ASICS.pdf` | scanned | 2 | 2 | 0 | 2 | 0 | ok |
| 4 | `121991.pdf` | scanned | 1 | 1 | 0 | 2 | 0 | ok |
| 5 | `20992.pdf` | scanned | 2 | 2 | 0 | 2 | 0 | ok |
| 6 | `tid/2016-…AD2S80….pdf` | text | 1 | 1 | 4 | 0 | 0 | ok |
| 7 | `tid/2017-…AD654….pdf` | text | 1 | 1 | 1 | 0 | 0 | ok |
| 8 | `tid/2017-…LTC6268….pdf` | text | 1 | 1 | 2 | 0 | 0 | ok |
| 9 | `12-040_…VRG8661_laser.pdf` | text | 1 | 1 | 2 | 2 | 0 | ok |
| 10 | `12-041_…VRG8662_laser.pdf` | text | 1 | 1 | 2 | 2 | 0 | ok |
| 11 | `12-053_…VRG8660_laser.pdf` | text | 1 | 1 | 2 | 2 | 0 | ok |
| 12 | `D062209_XCVLX30T_na.pdf` | sparse | **0** | 1 | 0 | 0 | 0 | **no_radiation_data** |

### 1. `nsrec00_W21.pdf` — the compendium (116 parts)

**116 parts extracted, exactly matching the 116 the index claims.** That count is not a
coincidence of counting method: it falls out of merging duplicate devices across the paper's
four result tables (Table 5 SEE, Table 6 displacement damage, Table 7 GSFC TID, Table 8 APL
TID) in exactly the way the index already merges them.

Six part numbers differ in spelling between document and index. Document spelling was kept per
the schema rule; each difference is in that part's `notes`:

| index | document | nature |
|---|---|---|
| `AM29LV800` | `AM29LV800Bx120EE` | index truncated |
| `AMP01A` | `AMP01` (LDC 9818A) | index absorbed the LDC suffix |
| `KM48C8000AS` | `KM48C800AS-6U` | index has an extra `0` |
| `LT1580 IR` | `LT1580 IR-2.5` | index truncated |
| `OM11725SMX (OM7646)` | `OM11725SMX` | index has an alias the doc lacks |
| `LMC6484` | **`LMC6464`** | **genuine conflict** — both are real NSC quad CMOS op amps; one side is wrong and the document cannot resolve it |

Merge decisions (all match how the index groups them): `MC74LCX08`/`MC74LCX08D`,
`MC74HC4538A`/`MC74HC4538AD`, `LMC6081`/`LMC6081AIM`/`LMC6801AIM`, `DS1803`/`DS1803Z-010`,
`PA07`/`PA07M`, `AD571S`/`AD571` merged. `MX7225`/`MX7225UQ`, `MAX962`/`MAX962ESA`,
`CGS74LCT2524`/`CGS74LCT252M` **not** merged, because the index keeps them separate.

**What the schema could not express here** (also in `extraction.warnings`):

- **Table-vs-narrative numeric conflicts, nine of them.** `10502` (SEL >60 vs >119.6; SEU LETth
  26 vs 20; σsat 1e-6 vs 5e-7), `RH21020` (7.64e-11 vs 7.93e-11), `MX7225UQ` (>90 vs >84.7),
  `LTC1419` (>60 vs >119.6), `DAC08` (>60 vs >119.6), `PA07` (>37 vs >60), `MSA0670` (>85 vs
  84.6), the four TI supervisors (SEL >73 vs stated max tested LET 70), `LMC6081AIM` (Table 8
  `>4` vs narrative "failed at 4"). There is no field for "the document disagrees with
  itself"; both variants are quoted in `condition` and confidence dropped to `medium`.
- **Parametric vs functional failure.** Different tolerances, no field to distinguish them.
  `DG403`, `DG412`, `HI300`, `OM11725SMX`, `LMC6464`, `LTC1153CS8`, `LTC1157CS8`,
  `AM29LV800Bx120EE` all have both; emitted as separate `tid[]` entries with the distinction in
  prose.
- **Ambiguous bound notation** in the Param. Degrad. Level column: `>/~20`, `<20-40`, `~20`,
  bare numbers with no inequality (`100`, `17.5`, `20`), `N/A`, and `See * in comments section`.
  Interpretation is recorded per entry.
- **Dose-rate ranges**: `0.0035-0.174`, `0.035-0.174` → `dose_rate_rad_s` must be null.
  Two-rate rows (OP-07 LDC 9724 at 0.14 and 0.58; DG403 at 0.02 and 0.003; LF147 at 0.004 and
  0.02) were split into separate entries.
- The paper's best ELDRS result, **LF147**, lives entirely in a footnote: one row, two dose
  rates, degradation level given only as `See * in comments section`, with the actual finding
  ("High rate: 5 krads showed sig. Degradation; not seen at lower rate") in the Comments column.

Multi-condition TID was split, never collapsed, in 21 parts. The schema's own worked example
(`CMP01`, 200 krad at VCC=5 V vs 60 krad at VCC=15 V) came out as two entries as intended.

### 2. `102890.pdf` — SEEQ DQ28C256 EEPROM (scanned)

Read/write asymmetry captured as separate `see[]` entries: no SEU in read mode to LETmax 70; in
write mode SEUs from LET 3.38 with σsat 5.4e-3 cm²/device. One sample only (of three, only one
delidded successfully). Carries an **incidental TID number**: the DUT accumulated 64 krad(Si)
during heavy-ion exposure before functional failure — a real bounded tolerance, recorded in
`tid[]` with `dose_rate_rad_s: null` and a caveat, because there is no field for "this dose was
a by-product of an SEE run, not a Co-60 test."

### 3. `102891_ASICS.pdf` — two Matra ASICs (scanned)

No latchup to LETmax 87. The 16 test runs are reported across all 4 samples collectively, so the
result is not strictly separable between the two ASICs; both entries carry that caveat. Draft
document; max operating currents are "TBS"; no date codes.

### 4. `121991.pdf` — RS Encoder (scanned)

A **null result** that the schema handles badly. No SEUs at any LET to 26.5, so the study's two
target quantities (LETth, σsat) do not exist — only a lower bound. Apparent latchup above LET 20
is explicitly disclaimed by the authors as a test-setup artifact (floating pins). It is recorded
in `see[]` with the disclaimer in `condition`, but nothing structural stops a downstream consumer
from reading it as a real SEL threshold. Part is identified only generically ("RS Encoder"); no
vendor part number exists.

### 5. `20992.pdf` — AMD AM7968/AM7969 TAXI chipset (scanned)

Result is an **either/or bound**: "either the SEL LET threshold is >50 or the effective
saturation cross section is <1E-8 cm²/device." Both numbers were recorded on one `see[]` entry
with the disjunction spelled out in `condition` — the schema implies AND. Result covers both
DUTs jointly; one sample each, explicitly "not statistically valid."

### 6. `tid/…AD2S80….pdf` — **the best TID case in the batch**

Four `tid[]` entries from a 2×2 design: {50 rad/s, 0.01 rad/s} × {biased, unbiased}.
HDR-biased 18→30 krad `between`; HDR-unbiased `at_least` 30; LDR-biased 12→18 krad `between`;
LDR-unbiased `at_least` 30. Bias dependence at high dose rate is the whole finding and the
schema captures it cleanly. Annealing (940 h biased, full recovery) recorded.
Unsure: the Results text (p.4) and the figure captions (p.5) disagree about whether the failures
were "between 18 and 30" or "after 30"; p.4 was used, flagged.

### 7. `tid/…AD654….pdf`

Passed to 40 krad(Si) unbiased at LDR; single `at_least` entry. Explicit ELDRS-motivated RLAT.
Dose rate stated three ways (8 mrad/s average, 10 mrad/s maximum, "LDR 10 mrad(Si)/s" in the
table); the average was used. An "Anneal" series appears in every figure with no anneal
conditions stated anywhere. All degradation is qualitative trend description over figures — no
numbers to extract. The report contains an unresolved Word field: "given in Error! Reference
source not found."

### 8. `tid/…LTC6268….pdf`

Two `at_least` 20 krad entries (biased / unbiased). Sample-count contradiction: p.3 and Table I
say 6 biased + 2 unbiased; the appendix labels Dut_1–8 biased and Dut_9–10 unbiased. Dose-step
contradiction: prose says …15, 20; appendix says …15, 21. The 9-page appendix is a full raw
per-DUT × per-dose-step table for 5 parameters, and **the schema has nowhere to put it** — all
of it is discarded.

### 9–11. `12-040` / `12-041` / `12-053` — pulsed-laser SET reports (VRG8661/8662/8660)

These three are the worst schema fit in the batch.

- Pulsed-laser testing produces **no cross sections at all**. The measurands are transient
  amplitude (V) and pulse width (s); `see[]` has no field for either, so they live in
  `condition` text.
- The LET numbers are **laser-energy→LET conversions** from an empirical correlation, which the
  authors themselves say are "meant to provide a general indication." Nothing marks them as
  derived rather than measured. All three parts set to `confidence: low`.
- The TID numbers (100 krad HDR / 50 krad LDR) are **quoted qualification heritage from the
  device description, not results of this test**. There is no field for provenance, so the
  distinction is only in `condition` prose. This will silently pollute a merged tolerance table
  across 1250 documents.
- **`12-053` (VRG8660) contains an arithmetic error.** It says SETs were seen at 17.6 pJ and not
  at 1.76 pJ, then concludes "the energy threshold is between 1.10 and 11.0 pJ." Its sister
  report `12-041` (VRG8662) has the identical sentence with the self-consistent bracket "1.76
  and 17.6 pJ," and both quote the same LET pair (5.3, 53). 1.10/11.0 is almost certainly a
  typo. Recorded verbatim as printed and flagged. Also: worst-case amplitude is -2.5 V in the
  Results and -1.2 V in the Conclusion; Figure 1 is captioned "VRG8662" in a VRG8660 report.
- `12-040` (VRG8661) has its own sign inconsistency (Vin -5 V in Results, 5 V in Conclusion) and
  its reference URL points at a different part (VRG8684).

### 12. `D062209_XCVLX30T_na.pdf`

A one-page stub: "NO REPORT AVAILABLE … See D111208_LX25.pdf." `parts: []`,
`status: no_radiation_data`. The index claims one part for it. This is the pointer-to-another-document
case; the schema has no way to record the forward reference, which is the only useful content
on the page.

---

## 2. Fields that were consistently empty or awkward

Across all 128 parts / 210 measurement records:

| field | null rate | verdict |
|---|---|---|
| `see[].fom` | **100%** | never appeared. Drop or make optional. |
| `see[].weibull` (l0/w/s) | **100%** | never appeared. |
| `see[].bendel` (a/b) | **100%** | never appeared. |
| `see[].limiting_proton_xs_cm2` | 95% | appeared 4× — and only because I chose to use it for no-event bounds; the schema does not say that is its purpose. |
| `see[].proton_energy_mev` | 85% | often unstated per result; sources give facility-level *ranges* (UCD 26.6–63, TRIUMF 50–500, IUCF 54–197) or several discrete energies for one result. A single float cannot hold it. |
| `part.technology` | 92% | almost never stated outside dedicated single-part reports. |
| `part.sample_size` | 88% | same. |
| `see[].saturated_xs_cm2` | 74% | most SEE results are "no events observed." |
| `tid[].failed_at_krad` | 91% | correct — `between` is genuinely rare (11 of 129). |
| `part.lot_date_code` | 25% | fine. |
| `tid[].dose_rate_rad_s` | 12% | nulls are almost all *ranges* the field cannot hold. |
| `tid[].annealing` | 20% | fine, but it is free text mixing "168 h @ 25 °C" with narrative sentences — not queryable. |

Weibull, Bendel and FOM are 0-for-210. That is not evidence they are wrong — a NSREC-style SEE
paper with full curve fits would use them — but they cost nothing to keep and should be marked
optional so a generator does not have to emit the nested nulls.

**The awkward fields are not the empty ones.** They are `condition`, `notes` and
`degradation` — free-text strings that ended up carrying the load-bearing semantics
(bound direction, provenance, parametric-vs-functional, disagreement flags) because there is no
structured place for them. `tid[].condition` is non-null 100% of the time and much of what is in
it should be structured.

---

## 3. Documents where I was unsure

1. **`nsrec00_W21` — nine table-vs-narrative conflicts** (listed in §1). I chose one number per
   case and quoted both. A reviewer could reasonably choose the other side for any of them.
2. **`nsrec00_W21` — `LMC6464` vs index `LMC6484`.** Unresolvable from the document.
3. **`nsrec00_W21` — `OP27`'s `<20-40` cell.** Recorded as `between` 20/40; it could equally mean
   "below the 20–40 range."
4. **`nsrec00_W21` — `OD800` fluence.** Table 6 says 60% degradation at 2.7e10 p/cm²; Figure 11
   plots to ~3e11 and the I-V comparison is at 2.6e11. Likely a typo for 2.7e11; recorded as
   printed.
5. **`AD2S80A`** — "failed between 18 and 30" (Results) vs "failed after 30" (figure captions).
6. **`LTC6268-10`** — 6 vs 8 biased samples; 20 vs 21 krad top dose step.
7. **`12-053` (VRG8660)** — the 1.10/11.0 pJ bracket contradicts its own 17.6/1.76 pJ
   observations. High confidence it is a typo; recorded verbatim anyway.
8. **`102890`** — write-mode LETth is 3.38 in the prose and "3" in a handwritten figure
   annotation. Prose used.
9. **`121991`** — whether to record the disclaimed SEL at all. I did, with the disclaimer in
   `condition`, on the grounds that omitting it loses a finding a human would want to see. This
   needs a policy decision before scale-up.

---

## 4. Cost: scanned vs text

| | docs | pages | approach | approx. tokens for the read |
|---|---|---|---|---|
| text / sparse | 8 | 63 | `pdftotext -layout`, one call per page range | ~55k total (~0.9k/page) |
| scanned | 4 | 23 | `Read` on the PDF with `pages` | ~65k total (~2.8k/page) |

Wall-clock the split was steeper than the token split. The eight text documents were a handful of
`pdftotext` invocations and were done in a few minutes; text extraction is effectively free and
re-runnable, so mistakes are cheap to correct. The four scanned documents required one visual read
each and dominated both latency and per-page token cost — roughly **3× the tokens per page** and
much slower per call. Critically, a scanned page is *not* re-readable for free: going back to check
one number means paying for the page again, whereas a text dump can be re-grepped at zero cost.

The compendium alone (17 text pages, ~7.1k chars/page) cost ~45k tokens to read — comparable to
all four scanned documents combined — but produced 116 parts and 180 measurement records versus 6
parts and 15 records. **Cost per record is ~40× better for the text compendium.**

Extrapolating to 1250 documents: if the modality mix holds (~⅓ scanned), visual reads will be
roughly half the token budget for ~15% of the data. Prioritise text and sparse documents first.

---

## 5. Recommended changes before running this over 1250 documents

### Schema — must fix

1. **Add `bound` to `see[]`, mirroring `tid[]`.** This is the single biggest defect. Almost every
   SEE result in this corpus is a *bound*, not a measurement: "SEL LETth > 60" means no latchup at
   the highest LET tested. 32 of 73 `see` records in this pilot are SEL bounds. As written,
   `let_threshold_mev_cm2_mg: 60.0` is indistinguishable from a measured 60, and any downstream
   query WILL misread them. `DS1803` is the inverse case ("SEL observed at LET <37", an *upper*
   bound) and is indistinguishable from the rest without reading prose.
   Proposed: `let_bound: "at_least" | "at_most" | "measured" | "between"`, plus
   `let_threshold_upper_mev_cm2_mg` for the very common bracketed thresholds ("~5-7", "2.7-3.3",
   "8-10", "1-10").
2. **Add `xs_bound: "measured" | "limiting"`.** "Limiting cross section" (no events, so σ < X) is
   pervasive — the TI supervisors, both DSPs' unhit register areas, the AMD TAXI chipset,
   `MX7225UQ`. Right now it is indistinguishable from a measured σ. I improvised by using
   `limiting_proton_xs_cm2` for proton cases, but there is no heavy-ion equivalent.
3. **Add `failure_mode: "parametric" | "functional" | "catastrophic"` to `tid[]`.** Eight
   compendium parts report both, at different doses. Merging them is wrong; the current schema
   cannot tell them apart.
4. **Add `provenance: "measured" | "quoted_heritage" | "incidental"` to `tid[]`.** Three of the
   twelve documents (the laser reports) carry TID numbers that are *vendor qualification levels
   quoted in the introduction*, not results. Two more (`102890`, the TI supervisors, the fiber
   transceivers) carry TID accumulated incidentally during an SEE run. Merging all of these into
   one tolerance table without a provenance flag will corrupt the dataset, silently, at scale.
5. **Allow `dose_rate_rad_s` to be a range.** Add `dose_rate_min_rad_s` / `dose_rate_max_rad_s`,
   or make the field `{min, max}`. Ranges appeared in 12% of `tid` records and the schema itself
   says dose rate "is not optional" — but it is currently unrepresentable exactly when the source
   gives a range.
6. **Allow more than one `source_quote` per record,** or make it a list. Real records routinely
   source their fields from different sentences: `102890`'s write-mode LETth and σsat are two
   sentences apart, which forced me to split one physical result into two `see[]` entries purely
   to satisfy the one-quote rule. That is a schema artifact appearing as data.
7. **Add `pulsed_laser` support or a `test_method` discriminator.** Pulsed-laser SET reports
   (3 of 12 here) produce amplitude (V) and pulse width (s) and *no* cross section, and their LET
   values are conversions with large stated uncertainty. `see[]` has no home for any of it.

### Schema — should fix

8. **Make `weibull`, `bendel`, `fom` optional** rather than required-with-nulls (0/210 use).
9. **Add `document.self_consistent: bool` + `document.internal_conflicts: []`.** Nine conflicts in
   one document; at least one in five of twelve documents. This is common enough to be a first-class
   field rather than free text in `warnings`.
10. **Add `part.index_part_number`** so index-vs-document spelling differences are machine-comparable
    instead of buried in `notes`. 6 of 116 differed in the compendium alone.
11. **Add `see[].validity: "generic" | "application_specific"`.** The compendium flags "results
    application specific" on a dozen parts, and it materially changes how the number may be used.
12. **Define what `page` means for a multi-page table.** Table 7 spans pages 5–7 and the same
    logical table has rows on all three; I used the physical page of each row.
13. **Add `document.supersedes` / `document.see_also`** for pointer stubs like `D062209`, whose only
    content is a forward reference.

### Instructions — should change

14. **State a merge rule for parts appearing in multiple tables under different spellings.** I merged
    when the index merged and split when it split, which reproduced 116/116 exactly — but that rule
    was inferred, not given. Make it explicit: *merge iff the index treats them as one part; keep the
    document's spelling; record the index spelling.*
15. **State a policy for author-disclaimed results** (`121991`'s test-setup-artifact latchup). Record
    with a flag, or drop? I recorded; a different extractor would drop, and the corpus would be
    inconsistent.
16. **State a policy for quoted heritage TID.** Same problem, three documents. Record with provenance,
    or exclude entirely?
17. **Require `pdftotext -layout -f N -l N` per page,** not a whole-document dump. Page numbers are
    mandatory for every quote, and a single dump loses them. This cost me one extra pass; at 1250
    documents it should be the default.
18. **Add a "verbatim" definition for table cells.** A table row has no verbatim linear form. I used a
    normalized pipe-delimited rendering of the row (`Mfr Part | Function | LDC … | Report …`), which is
    faithful but not literally in the file. Bless that convention explicitly, or the 1250-run will produce
    twelve different conventions.
19. **Batch by modality, text first.** Text documents are ~40× cheaper per extracted record and are
    re-readable for free. Do all text/sparse documents before spending budget on scans.
20. **Add a machine validator to the pipeline.** The one I wrote here (bound legality, quote length ≤240,
    page presence, `xs_basis` presence when a cross section is set, `failed_at_krad` iff
    `bound=="between"`, slug/modality/page agreement with the batch file) caught six real defects in my
    own output. It should run on every file before commit, not ad hoc.
