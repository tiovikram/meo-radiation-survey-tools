import Link from "next/link";

export default function Home() {
  return (
    <main style={{ maxWidth: 720, margin: "0 auto", padding: 40 }}>
      <h1 style={{ marginBottom: 8 }}>Radiation Survey Tools</h1>
      <p style={{ color: "var(--text-secondary)", marginBottom: 24 }}>
        Simulated radiation environment surveys across orbital regimes.
      </p>
      <ul style={{ listStyle: "none", display: "grid", gap: 12 }}>
        <li className="panel-card">
          <Link href="/tools/tid">
            <strong>TID Visualizer</strong>
          </Link>
          <p style={{ fontSize: "0.88rem", color: "var(--text-secondary)" }}>
            Total ionizing dose: fix two of shielding / dose / lifetime, solve
            the third across LEO to GEO. Ax8-ESP.
          </p>
        </li>
        <li className="panel-card">
          <Link href="/tools/parts">
            <strong>Part Survivability</strong>
          </Link>
          <p style={{ fontSize: "0.88rem", color: "var(--text-secondary)" }}>
            Part + orbit → tolerance vs. mission dose, required shielding, SEE
            rates, and provenance from 1,942 NEPP-tested parts. Comparables for
            everything else.
          </p>
        </li>
        <li className="panel-card">
          <Link href="/tools/see">
            <strong>SEE Visualizer</strong>
          </Link>
          <p style={{ fontSize: "0.88rem", color: "var(--text-secondary)" }}>
            Single event effect rates from part test data via Petersen&apos;s
            Figure of Merit, LEO to GEO.
          </p>
        </li>
        <li className="panel-card">
          <Link href="/tools/atox">
            <strong>ATOX Visualizer</strong>
          </Link>
          <p style={{ fontSize: "0.88rem", color: "var(--text-secondary)" }}>
            Atomic oxygen density, ram flux, and material erosion rates in
            LEO, solar mean and max.
          </p>
        </li>
        <li className="panel-card">
          <Link href="/tools/charging">
            <strong>Internal Charging Visualizer</strong>
          </Link>
          <p style={{ fontSize: "0.88rem", color: "var(--text-secondary)" }}>
            Internal charging current and minimum shielding per
            NASA-HDBK-4002B screening.
          </p>
        </li>
        <li className="panel-card">
          <Link href="/tools/tid-compare">
            <strong>TID Relative Difference</strong>
          </Link>
          <p style={{ fontSize: "0.88rem", color: "var(--text-secondary)" }}>
            Ratio heatmaps between belt-model pairings at a chosen shielding
            level.
          </p>
        </li>
        <li className="panel-card">
          <Link href="/validation">
            <strong>Validation</strong>
          </Link>
          <p style={{ fontSize: "0.88rem", color: "var(--text-secondary)" }}>
            Cell-by-cell comparison against the reference tool&apos;s published
            values.
          </p>
        </li>
      </ul>
    </main>
  );
}
