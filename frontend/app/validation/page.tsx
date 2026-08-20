"use client";

import { useEffect, useState } from "react";

interface ValidationCell {
  altitude_km: number;
  inclination_deg: number;
  reference_mm: number;
  ours_mm: number;
  ratio: number | null;
  both_capped: boolean;
}

interface ValidationResponse {
  fixture: {
    source: string;
    settings: Record<string, unknown>;
    notes: string[];
  };
  summary: {
    compared_cells: number;
    fraction_within: Record<string, number>;
  };
  panels: Record<string, ValidationCell[]>;
}

function ratioColor(ratio: number | null, capped: boolean): string {
  if (capped) return "var(--surface-raised)";
  if (ratio === null) return "var(--surface-raised)";
  const logr = Math.abs(Math.log10(ratio));
  if (logr <= Math.log10(1.25)) return "rgba(34,160,90,0.35)";
  if (logr <= Math.log10(2)) return "rgba(240,180,60,0.35)";
  return "rgba(220,70,70,0.4)";
}

interface SeeValidationCell {
  altitude_km: number;
  inclination_deg: number;
  reference_events_day: number;
  ours_events_day: number;
  ratio: number;
}

interface SeeValidationResponse {
  fixture: { settings: Record<string, unknown>; notes: string[] };
  summary: {
    compared_cells: number;
    figure_of_merit: number;
    fraction_within: Record<string, number>;
    finding: string;
  };
  panels: Record<string, SeeValidationCell[]>;
}

interface GenericCell {
  altitude_km: number;
  inclination_deg: number;
  reference: number;
  ours: number;
  ratio: number | null;
  excluded: boolean;
}

interface GenericValidationResponse {
  fixture: { settings: Record<string, unknown>; notes: string[] };
  summary: {
    compared_cells: number;
    fraction_within: Record<string, number>;
  };
  panels: Record<string, GenericCell[]>;
}

function GenericSection({
  title,
  data,
}: {
  title: string;
  data: GenericValidationResponse;
}) {
  return (
    <>
      <section className="panel-card" style={{ marginBottom: 20 }}>
        <h2>{title} — summary</h2>
        <table className="breakdown" style={{ maxWidth: 460 }}>
          <tbody>
            <tr>
              <th>Cells compared</th>
              <td className="num">{data.summary.compared_cells}</td>
            </tr>
            {Object.entries(data.summary.fraction_within).map(([k, v]) => (
              <tr key={k}>
                <th>Within {k.replace("factor_", "×").replace("_", ".")}</th>
                <td className="num">{(v * 100).toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
        <ul style={{ marginTop: 10, paddingLeft: 18, fontSize: "0.8rem", color: "var(--text-secondary)" }}>
          {data.fixture.notes.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      </section>
      {Object.entries(data.panels).map(([name, cells]) => (
        <section key={`${title}-${name}`} className="panel-card" style={{ marginBottom: 20 }}>
          <h2>
            {title} — {name} (ours / reference)
          </h2>
          <div style={{ overflowX: "auto" }}>
            <table style={{ borderCollapse: "collapse", fontSize: "0.7rem" }}>
              <tbody>
                {[...new Set(cells.map((c) => c.inclination_deg))]
                  .sort((a, b) => b - a)
                  .map((inc) => (
                    <tr key={inc}>
                      <th style={{ padding: 4 }}>{inc}°</th>
                      {cells
                        .filter((c) => c.inclination_deg === inc)
                        .map((c) => (
                          <td
                            key={c.altitude_km}
                            style={{
                              padding: "3px 5px",
                              textAlign: "center",
                              background: c.excluded
                                ? "var(--surface-raised)"
                                : ratioColor(c.ratio, false),
                              border: "1px solid var(--border)",
                              whiteSpace: "nowrap",
                            }}
                            title={`alt ${c.altitude_km} km, ratio ${c.ratio ?? "n/a"}`}
                          >
                            {c.ours.toExponential(1)}
                            <span style={{ color: "var(--text-secondary)" }}>
                              {" "}/ {c.reference.toExponential(1)}
                            </span>
                          </td>
                        ))}
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </section>
      ))}
    </>
  );
}

export default function ValidationPage() {
  const [data, setData] = useState<ValidationResponse | null>(null);
  const [seeData, setSeeData] = useState<SeeValidationResponse | null>(null);
  const [atoxData, setAtoxData] = useState<GenericValidationResponse | null>(null);
  const [icvData, setIcvData] = useState<GenericValidationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/validation")
      .then(async (r) => {
        if (!r.ok) throw new Error(`backend returned ${r.status}`);
        setData(await r.json());
      })
      .catch((e) => setError(String(e)));
    fetch("/api/validation/see")
      .then(async (r) => {
        if (r.ok) setSeeData(await r.json());
      })
      .catch(() => undefined);
    fetch("/api/validation/atox")
      .then(async (r) => {
        if (r.ok) setAtoxData(await r.json());
      })
      .catch(() => undefined);
    fetch("/api/validation/charging")
      .then(async (r) => {
        if (r.ok) setIcvData(await r.json());
      })
      .catch(() => undefined);
  }, []);

  return (
    <main style={{ maxWidth: 1400, margin: "0 auto", padding: 24 }}>
      <h1>Validation — ours vs. reference tool</h1>
      <p style={{ color: "var(--text-secondary)", margin: "8px 0 16px" }}>
        Cell-by-cell comparison against values transcribed from the Space
        Radiation Services TID Visualizer (shielding solve, 100 kRad, 10
        years). Divergence is reported, never fitted away.
      </p>

      {error && <div className="error-box">{error}</div>}

      {data && (
        <>
          <section className="panel-card" style={{ marginBottom: 20 }}>
            <h2>Summary</h2>
            <table className="breakdown" style={{ maxWidth: 460 }}>
              <tbody>
                <tr>
                  <th>Cells compared</th>
                  <td className="num">{data.summary.compared_cells}</td>
                </tr>
                {Object.entries(data.summary.fraction_within).map(([k, v]) => (
                  <tr key={k}>
                    <th>Within {k.replace("factor_", "×").replace("_", ".")}</th>
                    <td className="num">{(v * 100).toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <ul
              style={{
                marginTop: 12,
                paddingLeft: 18,
                fontSize: "0.82rem",
                color: "var(--text-secondary)",
              }}
            >
              {data.fixture.notes.map((n) => (
                <li key={n}>{n}</li>
              ))}
            </ul>
          </section>

          {Object.entries(data.panels).map(([name, cells]) => (
            <section key={name} className="panel-card" style={{ marginBottom: 20 }}>
              <h2>TID — {name === "leo" ? "LEO" : "MEO – GEO"} (ours / reference, mm Al)</h2>
              <div style={{ overflowX: "auto" }}>
                <PanelTable cells={cells} />
              </div>
            </section>
          ))}
        </>
      )}

      {seeData && (
        <>
          <section className="panel-card" style={{ marginBottom: 20 }}>
            <h2>SEE — summary</h2>
            <table className="breakdown" style={{ maxWidth: 460 }}>
              <tbody>
                <tr>
                  <th>Cells compared</th>
                  <td className="num">{seeData.summary.compared_cells}</td>
                </tr>
                <tr>
                  <th>Figure of Merit</th>
                  <td className="num">
                    {seeData.summary.figure_of_merit.toExponential(3)}
                  </td>
                </tr>
                {Object.entries(seeData.summary.fraction_within).map(([k, v]) => (
                  <tr key={k}>
                    <th>Within {k.replace("factor_", "×").replace("_", ".")}</th>
                    <td className="num">{(v * 100).toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p style={{ marginTop: 10, fontSize: "0.82rem", color: "var(--text-secondary)" }}>
              {seeData.summary.finding}
            </p>
          </section>

          {Object.entries(seeData.panels).map(([name, cells]) => (
            <section key={`see-${name}`} className="panel-card" style={{ marginBottom: 20 }}>
              <h2>SEE — {name === "leo" ? "LEO" : "MEO – GEO"} (ours / reference, events/day)</h2>
              <div style={{ overflowX: "auto" }}>
                <table style={{ borderCollapse: "collapse", fontSize: "0.72rem" }}>
                  <tbody>
                    {[...new Set(cells.map((c) => c.inclination_deg))]
                      .sort((a, b) => b - a)
                      .map((inc) => (
                        <tr key={inc}>
                          <th style={{ padding: 4 }}>{inc}°</th>
                          {cells
                            .filter((c) => c.inclination_deg === inc)
                            .map((c) => (
                              <td
                                key={c.altitude_km}
                                style={{
                                  padding: "3px 5px",
                                  textAlign: "center",
                                  background: ratioColor(c.ratio, false),
                                  border: "1px solid var(--border)",
                                  whiteSpace: "nowrap",
                                }}
                                title={`alt ${c.altitude_km} km, ratio ${c.ratio}`}
                              >
                                {c.ours_events_day.toExponential(1)}
                                <span style={{ color: "var(--text-secondary)" }}>
                                  {" "}/ {c.reference_events_day.toExponential(1)}
                                </span>
                              </td>
                            ))}
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </section>
          ))}
        </>
      )}

      {atoxData && <GenericSection title="ATOX (density, atoms/cm³)" data={atoxData} />}
      {icvData && <GenericSection title="Internal Charging (min shielding, mm)" data={icvData} />}
    </main>
  );
}

function PanelTable({ cells }: { cells: ValidationCell[] }) {
  const altitudes = [...new Set(cells.map((c) => c.altitude_km))];
  const inclinations = [...new Set(cells.map((c) => c.inclination_deg))].sort(
    (a, b) => b - a,
  );
  const byKey = new Map(
    cells.map((c) => [`${c.altitude_km}:${c.inclination_deg}`, c]),
  );
  return (
    <table style={{ borderCollapse: "collapse", fontSize: "0.72rem" }}>
      <thead>
        <tr>
          <th style={{ padding: 4 }}>inc\alt</th>
          {altitudes.map((a) => (
            <th key={a} style={{ padding: 4 }}>
              {a}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {inclinations.map((inc) => (
          <tr key={inc}>
            <th style={{ padding: 4 }}>{inc}°</th>
            {altitudes.map((alt) => {
              const cell = byKey.get(`${alt}:${inc}`);
              if (!cell) return <td key={alt} />;
              return (
                <td
                  key={alt}
                  style={{
                    padding: "3px 5px",
                    textAlign: "center",
                    background: ratioColor(cell.ratio, cell.both_capped),
                    border: "1px solid var(--border)",
                    whiteSpace: "nowrap",
                  }}
                  title={`ratio ${cell.ratio ?? "n/a (capped)"}`}
                >
                  {cell.ours_mm}
                  <span style={{ color: "var(--text-secondary)" }}>
                    {" "}
                    / {cell.reference_mm}
                  </span>
                </td>
              );
            })}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
