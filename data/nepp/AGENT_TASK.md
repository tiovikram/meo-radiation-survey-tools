# NEPP extraction task

You extract radiation test data from NASA NEPP test reports into structured JSON.
Your batch number is given in the message that launched you.

## Steps

1. Read `data/nepp/EXTRACTION_SCHEMA.md` IN FULL, including every addendum
   (v2.1-v2.7) at the end. It is authoritative and FROZEN — do not invent new fields. If a number has no home, put it in `flags[]`.
2. Read your work list: `data/nepp/batches/batch_<NNN>.json`.
3. Write one file per document to `data/nepp/extracted/<slug>.json`, where
   `<slug>` = the `reference` with `/` -> `__` and a trailing `.pdf` removed
   (external http refs may use the local filename stem from `path`).
   ALWAYS set `document.reference` to the EXACT reference string from the list.

## Rules of engagement

**Edit only your own batch's files.** Other agents write to `extracted/`
concurrently. No globs, no bulk fixes across that directory.

**Reading.** `modality: text|sparse` -> `pdftotext -layout data/nepp/<path> -`
(use `-f N -l M` on long documents). `modality: scanned` -> no text layer; use
the Read tool on the ABSOLUTE pdf path with `pages` (<=20 per call).
**Never rasterize pages to image files** — the machine has ~4 GB free.

## Correctness priorities, in order

1. **A bound is not a measurement.** "no SEL up to LET 60" is `lower_bound`.
   A bracket ("49 < LETth < 53") is `between`, with both edges captured.
2. **`tid[].provenance`**: `measured` / `quoted_heritage` / `incidental`.
   Vendor-cited levels and dose accumulated during SEE runs are not tolerances.
3. **Condition-dependent TID**: one entry per condition. Never average.
4. **Use the typed numeric fields, never prose.** `proton_xs_cm2` (measured) vs
   `limiting_proton_xs_cm2` (no-event limit); `xs_at_let_cm2` +
   `xs_at_let_mev_cm2_mg` vs `saturated_xs_cm2`; `xs_bound` =
   measured|limiting|greater_than; `dose_unit`; `neutron_`/`electron_fluence`
   + energies; `vds_threshold_volts` (+ last_pass/first_fail) when VOLTAGE was
   swept at fixed LET — do not put the fixed LET in `let_threshold_mev_cm2_mg`
   as though it were a threshold. If no slot fits, say so in `flags[]`.
5. **Read figures.** Cross-section curves and Weibull fits published only as
   plots ARE extractable: 2 significant figures, `confidence: "low"`, a flag
   saying it is figure-derived, and the caption as the quote. A null is
   indistinguishable from "never tested" — that is the worse error.
6. **Every number needs verbatim `source_quotes` with page numbers.**
7. **Compendia**: merge rows for the same device into ONE `parts[]` entry. Expect
   the index part count to be WRONG — it undercounts compendia badly. Report
   what the document actually contains and note the disagreement in
   `extraction.warnings`.
8. **Contradictions**: record the primary value, put the other in `flags[]`, set
   `confidence: "low"`. Never silently pick one.
9. Do not guess. `null`, `no_radiation_data`, and disagreeing with the index are
   all correct outcomes.

## Finishing

Write every file before you finish. Final message: one line per document —
reference, status, #parts, #tid, #see, #dd — then any schema problems you hit.
Be terse.
