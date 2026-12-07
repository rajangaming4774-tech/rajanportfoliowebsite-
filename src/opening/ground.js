import { Vector3 } from 'three'
import { SEGMENTS, SIZE, heightAt } from './terrain'

// The rendered terrain surface: a height grid sampled from terrain.js, shared by the
// terrain mesh and everything placed on it, plus the low golden-hour sun direction.

export const SUN_DIR = new Vector3(Math.sin(0.35) * Math.cos(0.06), Math.sin(0.06), -Math.cos(0.35) * Math.cos(0.06)).normalize()

/* ---------- the height grid (shared by the terrain mesh and everything placed on it) ---------- */

export const STEP = SIZE / SEGMENTS
export const HALF = SIZE / 2
let grid = null
export function heightGrid() {
  if (grid) return grid
  const n = SEGMENTS + 1
  const h = new Float32Array(n * n)
  for (let iz = 0; iz < n; iz++) {
    for (let ix = 0; ix < n; ix++) h[iz * n + ix] = heightAt(-HALF + ix * STEP, -HALF + iz * STEP)
  }
  grid = { n, h }
  return grid
}

// Exact height of the rendered terrain surface (same triangulation as the mesh).
export function groundY(x, z) {
  const { n, h } = heightGrid()
  const gx = Math.min(n - 1.001, Math.max(0, (x + HALF) / STEP))
  const gz = Math.min(n - 1.001, Math.max(0, (z + HALF) / STEP))
  const ix = Math.floor(gx)
  const iz = Math.floor(gz)
  const fx = gx - ix
  const fz = gz - iz
  const h00 = h[iz * n + ix]
  const h10 = h[iz * n + ix + 1]
  const h01 = h[(iz + 1) * n + ix]
  const h11 = h[(iz + 1) * n + ix + 1]
  if (fx + fz <= 1) return h00 + fx * (h10 - h00) + fz * (h01 - h00)
  return h11 + (1 - fx) * (h01 - h11) + (1 - fz) * (h10 - h11)
}

export function slopeFromGrid(x, z) {
  const e = STEP
  const g = Math.hypot(groundY(x + e, z) - groundY(x - e, z), groundY(x, z + e) - groundY(x, z - e)) / (2 * e)
  return Math.min(1, g / 1.6)
}


/* ---------- the opening shot ---------- */

// Camera path in plan (x, z), with heights above the local ground: from high behind
// Rajan's right, sweeping round to end low over his LEFT shoulder (so he stands on the
// right of frame and the titles have the left). Trees and tall grass keep clear of it.
export const SHOT = [
  [34, 30, 13],
  [16, 19, 6],
  [4, 9.5, 2.6],
  [-2.1, 4.4, 1.75],
]

export function distToShot(x, z) {
  let best = Infinity
  for (let i = 0; i < SHOT.length - 1; i++) {
    const [ax, az] = SHOT[i]
    const [bx, bz] = SHOT[i + 1]
    const dx = bx - ax
    const dz = bz - az
    const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
    best = Math.min(best, Math.hypot(x - (ax + dx * t), z - (az + dz * t)))
  }
  return best
}
