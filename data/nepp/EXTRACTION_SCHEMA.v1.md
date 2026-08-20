# NEPP test-report extraction schema (v1)

One JSON file per source document, written to `data/nepp/extracted/<slug>.json`
where `<slug>` is the document reference with `/` → `__` and `.pdf` stripped.

A document may describe MANY parts (compendium papers cover up to 116). Emit one
entry in `parts[]` per distinct part the document actually reports data for.

## Hard rules

1. **Never invent a number.** If the document does not state it, use `null`.
2. **Every extracted number carries `source_quote` (verbatim, ≤240 chars) and `page`.**
   If you cannot quote it, you may not report it.
3. **Tolerances are bounded, not points.** Use `bound`:
   - `at_least`  — parts passed through this level (test stopped there)
   - `failed_at` — parts went out of spec at this level
   - `between`   — passed at `value_krad`, failed at `failed_at_krad`
4. **Conditions matter.** TID tolerance is frequently bias/voltage dependent
   (e.g. 200 krad at VCC=5V but 60 krad at VCC=15V). Emit a SEPARATE entry in
   `tid[]` for each distinct condition. Never collapse them.
5. **Dose rate is not optional** when stated — ELDRS makes it load-bearing.
6. Units: TID in krad(Si); LET in MeV·cm²/mg; cross-sections in cm²
   (state `xs_basis`: `per_bit` | `per_device`); proton energy in MeV.
   Convert to these units and say so in `notes` if the source differs.

## Shape

```json
{
  "document": {
    "reference": "tid/PPM-98-015.pdf",
    "title": "Radiation Report on CMP-01 (Analog Devices)",
    "date": "1998-05-18",
    "document_number": "PPM-98-015",
    "authors": ["K. Sahu", "S. Kniffin"],
    "test_facility": "Co60 gamma",
    "modality": "text",
    "pages": 8
  },
  "parts": [{
    "part_number": "CMP-01",
    "manufacturer": "Analog Devices",
    "function": "Voltage Comparator",
    "technology": "Bipolar",
    "lot_date_code": "9729",
    "sample_size": 8,
    "tid": [{
      "value_krad": 200.0, "bound": "at_least", "failed_at_krad": null,
      "condition": "VCC = 5V", "dose_rate_rad_s": 0.33,
      "annealing": "25C bias, 240 h", "source_quote": "...", "page": 1
    }],
    "see": [{
      "effect": "SEU",
      "let_threshold_mev_cm2_mg": null, "saturated_xs_cm2": null,
      "xs_basis": null,
      "weibull": {"l0": null, "w": null, "s": null},
      "limiting_proton_xs_cm2": null,
      "proton_energy_mev": null,
      "bendel": {"a": null, "b": null},
      "fom": null,
      "condition": null, "source_quote": null, "page": null
    }],
    "dd": [{
      "proton_fluence_p_cm2": null, "proton_energy_mev": null,
      "parameter": null, "degradation": null,
      "source_quote": null, "page": null
    }],
    "confidence": "high",
    "notes": null
  }],
  "extraction": {
    "status": "ok",
    "warnings": [],
    "parts_claimed_by_index": 1
  }
}
```

## Field notes

- `effect` ∈ `SEU|SEL|SET|SEFI|SEGR|SEB|SEDR|SEE` (use the most specific stated).
- `confidence`: `high` = numbers stated plainly in text/table; `medium` = required
  interpretation or unit conversion; `low` = read off a figure, or scan quality poor.
- `status`: `ok` | `no_radiation_data` | `unreadable`. Use `no_radiation_data` for
  facility/methodology papers that report no part results — that is a valid outcome,
  not a failure.
- Empty arrays are fine; omit nothing. `parts[]` may be `[]` with an explanatory note.
- Part numbers: keep the document's spelling. The index's spelling is in the task
  input as `index_parts` — if they differ, still use the document's, and note it.
