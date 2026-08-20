/** Sequential colormap for the TID heatmaps.
 *
 * Control points sampled from matplotlib's "rocket_r"-style ramp (cream ->
 * deep maroon/black), the visual language of the reference tool.  It is a
 * perceptually ordered single-direction ramp (light = low, dark = high) --
 * magnitude encoding per the dataviz method, not a rainbow.
 */

const CONTROL_POINTS: [number, number, number][] = [
  [250, 235, 221], // 0.00 cream
  [246, 199, 169], // 0.15
  [240, 160, 129], // 0.30
  [233, 114, 88],  // 0.45
  [211, 68, 79],   // 0.60
  [166, 34, 90],   // 0.75
  [107, 24, 85],   // 0.88
  [38, 12, 44],    // 1.00 near-black plum
];

export function colorFor(fraction: number): string {
  const t = Math.min(1, Math.max(0, fraction));
  const scaled = t * (CONTROL_POINTS.length - 1);
  const low = Math.floor(scaled);
  const high = Math.min(low + 1, CONTROL_POINTS.length - 1);
  const mix = scaled - low;
  const channel = (index: number) =>
    Math.round(
      CONTROL_POINTS[low][index] * (1 - mix) + CONTROL_POINTS[high][index] * mix,
    );
  return `rgb(${channel(0)}, ${channel(1)}, ${channel(2)})`;
}

/** Diverging blue -> white -> red ramp for the SEE tool's log-scale rate
 * maps (the reference tool's coolwarm visual language: blue = quiet, red =
 * high event rate). */
const DIVERGING_POINTS: [number, number, number][] = [
  [59, 76, 192],   // 0.00 deep blue
  [124, 159, 249], // 0.25
  [220, 220, 222], // 0.50 neutral
  [245, 156, 125], // 0.75
  [180, 4, 38],    // 1.00 deep red
];

function sample(points: [number, number, number][], t: number): [number, number, number] {
  const clamped = Math.min(1, Math.max(0, t));
  const scaled = clamped * (points.length - 1);
  const low = Math.floor(scaled);
  const high = Math.min(low + 1, points.length - 1);
  const mix = scaled - low;
  return [0, 1, 2].map((i) =>
    Math.round(points[low][i] * (1 - mix) + points[high][i] * mix),
  ) as [number, number, number];
}

/** Viridis-style ramp for the internal charging tool's shielding maps (the
 * reference tool's visual language). */
const VIRIDIS_POINTS: [number, number, number][] = [
  [68, 1, 84],
  [59, 82, 139],
  [33, 145, 140],
  [94, 201, 98],
  [253, 231, 37],
];

export function viridisColorFor(fraction: number): string {
  const [r, g, b] = sample(VIRIDIS_POINTS, fraction);
  return `rgb(${r}, ${g}, ${b})`;
}

export function viridisIsDark(fraction: number): boolean {
  const [r, g, b] = sample(VIRIDIS_POINTS, fraction);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b < 140;
}

/** Blues-style sequential ramp for the ATOX density maps. */
const BLUES_POINTS: [number, number, number][] = [
  [247, 251, 255],
  [198, 219, 239],
  [107, 174, 214],
  [33, 113, 181],
  [8, 48, 107],
];

export function bluesColorFor(fraction: number): string {
  const [r, g, b] = sample(BLUES_POINTS, fraction);
  return `rgb(${r}, ${g}, ${b})`;
}

export function bluesIsDark(fraction: number): boolean {
  const [r, g, b] = sample(BLUES_POINTS, fraction);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b < 140;
}

export function divergingColorFor(fraction: number): string {
  const [r, g, b] = sample(DIVERGING_POINTS, fraction);
  return `rgb(${r}, ${g}, ${b})`;
}

export function divergingIsDark(fraction: number): boolean {
  const [r, g, b] = sample(DIVERGING_POINTS, fraction);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b < 140;
}

/** Relative luminance for text-contrast switching on cells. */
export function isDark(fraction: number): boolean {
  const t = Math.min(1, Math.max(0, fraction));
  const scaled = t * (CONTROL_POINTS.length - 1);
  const low = Math.floor(scaled);
  const high = Math.min(low + 1, CONTROL_POINTS.length - 1);
  const mix = scaled - low;
  const channel = (index: number) =>
    CONTROL_POINTS[low][index] * (1 - mix) + CONTROL_POINTS[high][index] * mix;
  const luminance =
    0.2126 * channel(0) + 0.7152 * channel(1) + 0.0722 * channel(2);
  return luminance < 140;
}
