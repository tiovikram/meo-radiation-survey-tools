"use client";

import { useState } from "react";

type Survey = {
  resolution: Record<string, unknown> & { tier?: string; matched?: string; note?: string };
  part?: Record<string, any> | null;
  comparables: { part: Record<string, any>; score: number; reasons: string[] }[];
  tid?: Record<string, any> | null;
  see?: Record<string, any> | null;
  provenance: Record<string, any>;
};

export default function PartsPage() {
  const [partNumber, setPartNumber] = useState("");
  const [description, setDescription] = useState("");
  const [altitude, setAltitude] = useState(10000);
  const [inclination, setInclination] = useState(55);
  const [shielding, setShielding] = useState(4);
  const [years, setYears] = useState(7);
  const [allowLlm, setAllowLlm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Survey | null>(null);

  async function run() {
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const response = await fetch("/api/parts/survey", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          part_number: partNumber.trim() || null,
          description: description.trim() || null,
          altitude_km: altitude,
          inclination_deg: inclination,
          shielding_mm: shielding,
          lifetime_years: years,
          allow_llm_resolution: allowLlm,
        }),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail ?? body.error ?? "request failed");
      setResult(body);
    } catch (problem) {
      setError(String(problem));
    } finally {
      setBusy(false);
    }
  }

  const tid = result?.tid;
  const see = result?.see;

  return (
    <main style={{ maxWidth: 960, margin: "0 auto", padding: 24 }}>
      <h1>Part Survivability</h1>
      <p style={{ color: "#555" }}>
        Hand it a part and an orbit; it joins NEPP test data to the environment
        tools. Unknown parts fall back to structured comparables (optionally a
        local Claude session for parts outside NEPP).
      </p>

      <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "end", margin: "16px 0" }}>
        <label>Part number<br />
          <input value={partNumber} onChange={(e) => setPartNumber(e.target.value)}
                 placeholder='e.g. CMP-01 (optional)' style={{ width: 180 }} />
        </label>
        <label>Altitude (km)<br />
          <input type="number" value={altitude} onChange={(e) => setAltitude(+e.target.value)} style={{ width: 100 }} />
        </label>
        <label>Inclination (°)<br />
          <input type="number" value={inclination} onChange={(e) => setInclination(+e.target.value)} style={{ width: 80 }} />
        </label>
        <label>Shielding (mm Al)<br />
          <input type="number" step="0.5" value={shielding} onChange={(e) => setShielding(+e.target.value)} style={{ width: 80 }} />
        </label>
        <label>Lifetime (yr)<br />
          <input type="number" value={years} onChange={(e) => setYears(+e.target.value)} style={{ width: 70 }} />
        </label>
        <label style={{ display: "flex", gap: 6, alignItems: "center" }}>
          <input type="checkbox" checked={allowLlm} onChange={(e) => setAllowLlm(e.target.checked)} />
          Claude fallback
        </label>
      </div>

      <label style={{ display: "block", margin: "0 0 16px" }}>
        …or describe the part in plain text
        <br />
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              run();
            }
          }}
          placeholder='e.g. "commercial 4Gb NAND flash from Samsung" or "bipolar voltage comparator similar to LM139" — with Claude fallback checked, an unknown part is identified via web search first'
          rows={2}
          style={{ width: "100%", maxWidth: 720, fontFamily: "inherit" }}
        />
      </label>

      <button
        onClick={run}
        disabled={busy || (!partNumber.trim() && !description.trim())}
        style={{ padding: "10px 28px", fontSize: 16, marginBottom: 16 }}
      >
        {busy ? "Running…" : "Survey"}
      </button>

      {error && <p style={{ color: "#b00" }}>{error}</p>}

      {result && (
        <>
          <section style={box}>
            <h2>Resolution — {String(result.resolution.tier)}</h2>
            <p>
              Matched: <b>{String(result.resolution.matched ?? "none")}</b>
              {result.resolution.note && (
                <span style={{ color: "#b06000" }}> — {String(result.resolution.note)}</span>
              )}
            </p>
            {result.comparables.length > 0 && (
              <ul>
                {result.comparables.map((c) => (
                  <li key={c.part.part_number}>
                    <b>{c.part.part_number}</b> (score {c.score}) — {c.reasons.join("; ")}
                  </li>
                ))}
              </ul>
            )}
          </section>

          {tid && (
            <section style={box}>
              <h2>Total Ionizing Dose</h2>
              <p style={{ fontSize: 18 }}>
                Mission dose <b>{tid.mission_dose_krad} krad</b> behind {tid.shielding_mm} mm Al
                over {tid.lifetime_years} yr
                {tid.evaluated_at && (
                  <span style={{ color: "#777" }}>
                    {" "}(cell {tid.evaluated_at.altitude_km} km / {tid.evaluated_at.inclination_deg}°)
                  </span>
                )}
              </p>
              {tid.survives !== null && tid.survives !== undefined ? (
                <p style={{ fontSize: 18 }}>
                  Tolerance <b>{tid.tolerance.qualified_to_krad} krad</b>
                  {tid.demonstrated_failure_krad && <> (failure demonstrated at {tid.demonstrated_failure_krad} krad)</>}
                  {" → "}
                  <b style={{ color: tid.survives ? "#0a0" : "#b00" }}>
                    {tid.survives ? "SURVIVES" : "DOES NOT SURVIVE"}
                  </b>{" "}
                  (margin {tid.margin_factor}×). Needs <b>{tid.required_shielding_mm} mm</b> Al.
                </p>
              ) : (
                <p>{tid.note}</p>
              )}
              {tid.tolerance?.bound === "mixed" && (
                <p style={{ color: "#b06000" }}>
                  ⚠ Tolerance is condition-dependent or non-monotonic — see per-condition rows in the part data.
                </p>
              )}
              <p style={{ color: "#777" }}>{tid.margin_note}</p>
            </section>
          )}

          {see && (
            <section style={box}>
              <h2>Single Event Effects</h2>
              {see.soft_error ? (
                <p style={{ fontSize: 18 }}>
                  Soft-error rate ≈ <b>{Number(see.soft_error.events_per_day).toExponential(2)}</b>/day
                  ({Number(see.soft_error.events_per_year).toFixed(1)}/yr) — FOM{" "}
                  {Number(see.soft_error.figure_of_merit).toExponential(2)} via {see.soft_error.fom_basis}
                </p>
              ) : null}
              {see.destructive ? (
                <ul>
                  {see.destructive.map((d: any, i: number) => (
                    <li key={i}>
                      <b>{d.effect}</b>: {d.screen}
                      {d.vds_threshold_volts && <> — Vds threshold {d.vds_threshold_volts} V</>}
                    </li>
                  ))}
                </ul>
              ) : null}
              {see.note && <p>{see.note}</p>}
              {see.destructive_note && <p style={{ color: "#777" }}>{see.destructive_note}</p>}
            </section>
          )}

          <section style={box}>
            <h2>Provenance</h2>
            <p>
              {result.provenance.documents?.length ?? 0} test document(s),{" "}
              {result.provenance.independent_document_count} independent.
              {result.provenance.caveats?.length > 0 && (
                <> Caveats: {result.provenance.caveats.join(", ")}.</>
              )}
            </p>
            <ul>
              {(result.provenance.documents ?? []).map((doc: any, i: number) => (
                <li key={i}>
                  {doc.document} {doc.date && <>({doc.date})</>} — {doc.tid_records} TID / {doc.see_records} SEE records
                  {doc.test_facility && <>, {doc.test_facility}</>}
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </main>
  );
}

const box: React.CSSProperties = {
  border: "1px solid #ddd",
  borderRadius: 8,
  padding: "12px 16px",
  margin: "12px 0",
};
