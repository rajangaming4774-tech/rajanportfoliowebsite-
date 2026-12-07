import { createNoise } from './noise'

// The opening landscape: a grassy ridge (where Rajan stands, at the origin) looking
// west (-z) down into a valley with a winding dirt road, rolling hills and forest,
// and big ridged mountain ranges far away. Everything that sits on the ground uses
// heightAt(), so nothing floats or sinks.

export const SIZE = 640 // metres across
export const SEGMENTS = 224

const N = createNoise(1899)

// the road, as a polyline in plan (x, z), climbing out of the valley past the ridge
export const ROAD = [
  [70, 150], [44, 96], [26, 54], [14, 22], [9, 4], [10, -18], [18, -46], [12, -82],
  [-10, -120], [-34, -160], [-30, -210], [-6, -260], [26, -300],
]
export const ROAD_HALF_WIDTH = 2.1

function distToRoad(x, z) {
  let best = Infinity
  let along = 0
  let total = 0
  for (let i = 0; i < ROAD.length - 1; i++) {
    const [ax, az] = ROAD[i]
    const [bx, bz] = ROAD[i + 1]
    const dx = bx - ax
    const dz = bz - az
    const len2 = dx * dx + dz * dz
    const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / len2))
    const px = ax + dx * t
    const pz = az + dz * t
    const d = Math.hypot(x - px, z - pz)
    if (d < best) {
      best = d
      along = total + t * Math.sqrt(len2)
    }
    total += Math.sqrt(len2)
  }
  return { d: best, along }
}

const smooth = (a, b, v) => {
  const t = Math.max(0, Math.min(1, (v - a) / (b - a)))
  return t * t * (3 - 2 * t)
}

// Raw natural height before the road is cut in.
function naturalHeight(x, z) {
  const r = Math.hypot(x, z)
  // rolling ground everywhere
  let h = N.fbm(x * 0.006, z * 0.006, 5) * 9 + N.fbm(x * 0.03, z * 0.03, 3) * 1.2
  // the valley floor to the west, below the ridge
  h -= 14 * smooth(10, 90, -z) * smooth(260, 120, Math.abs(x))
  // the ridge Rajan stands on
  h += 6 * Math.exp(-(x * x + (z - 6) * (z - 6)) / (2 * 28 * 28))
  // distant mountain ranges, steeper and taller with distance
  const m = smooth(150, 300, r)
  h += m * (N.ridged(x * 0.004 + 3.1, z * 0.004 - 1.7, 6) * 120 + N.fbm(x * 0.002, z * 0.002, 3) * 35)
  return h
}

// A small level brow on the ridge where Rajan stands (and the camera ends up), so the
// ground drops away in front of him instead of rising behind him.
const BROW = { x: -0.6, z: 2.4, r: 11 }
const BROW_H = naturalHeight(0, 0)
function baseHeight(x, z) {
  const h = naturalHeight(x, z)
  const d = Math.hypot(x - BROW.x, z - BROW.z)
  if (d >= BROW.r) return h
  const k = 1 - smooth(BROW.r * 0.45, BROW.r, d)
  return h + (BROW_H - h) * k
}

// Height with the road graded in: the road follows a smoothed version of the ground
// and blends back into the hillside over a few metres.
export function heightAt(x, z) {
  const h = baseHeight(x, z)
  const { d } = distToRoad(x, z)
  if (d > ROAD_HALF_WIDTH + 6) return h
  // road surface height: average of the ground around it (a graded cut)
  const s = 5
  const graded = (baseHeight(x + s, z) + baseHeight(x - s, z) + baseHeight(x, z + s) + baseHeight(x, z - s) + h) / 5 - 0.12
  const k = 1 - smooth(ROAD_HALF_WIDTH, ROAD_HALF_WIDTH + 6, d)
  return h + (graded - h) * k
}

export function roadInfo(x, z) {
  return distToRoad(x, z)
}

// Ground slope (0 flat … 1 vertical-ish) from finite differences.
export function slopeAt(x, z) {
  const e = 1.5
  const dx = heightAt(x + e, z) - heightAt(x - e, z)
  const dz = heightAt(x, z + e) - heightAt(x, z - e)
  const g = Math.hypot(dx, dz) / (2 * e)
  return Math.min(1, g / 1.6)
}

export const noise = N
export { smooth }
