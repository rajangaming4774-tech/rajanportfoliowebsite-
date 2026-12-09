// Walking gait for the rigged human, worked out from published gait-cycle kinematics
// (physio-pedia "The Gait Cycle", Orthobullets / AAPM&R "determinants of gait"):
//   - heel strike with the toes up, knee almost straight, hip ~30° flexed
//   - the knee gives a little as the leg takes the weight, then straightens at mid-stance
//   - the heel peels off the ground and the foot rolls over the toes; the knee is
//     ~35-40° bent at toe-off and ~60° in early swing so the foot clears the ground
//   - the pelvis is lowest when both feet are down and highest at mid-stance
// Everything is in the model's own metres, for a 0.83 m hip-to-ankle leg; `u` is a
// leg's position in its own cycle (0 = heel strike, WALK_DUTY = toe-off).
// Pure functions writing into caller-owned objects: nothing is allocated per frame.

export const THIGH = 0.42
export const SHIN = 0.41
export const LEG = THIGH + SHIN
export const WALK_DUTY = 0.6 // share of the cycle a foot is on the ground

const DEG = Math.PI / 180
const TOE = 0.17 // ankle → toe pivot: the heel-off roll
const HEEL = 0.05 // ankle → heel: the heel-strike rocker
const STRIKE = 16 // toes-up angle at heel strike, degrees
const CONTACT_KNEE = 8

const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v)
const smooth = (t) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t))
// hip → ankle distance for a knee bent `k` degrees
export const legLen = (k) => Math.sqrt(THIGH * THIGH + SHIN * SHIN + 2 * THIGH * SHIN * Math.cos(k * DEG))

const TO = { x: 0, ay: 0, pitch: 0 }

/** Step geometry for a walking speed (m/s at the model's own size). Fills `g`. */
export function walkParams(rel, g) {
  // How far the body travels over a planted foot: steps lengthen with pace
  // (~114 steps/min at 1.2 m/s, ~150 at a brisk 1.9 m/s).
  g.tr = clamp(0.46 + 0.25 * rel, 0.45, 0.92)
  g.a = 0.37 * g.tr // the ankle lands this far ahead of the hip
  g.rate = rel > 0.05 ? (rel * WALK_DUTY) / g.tr : 0 // cycles per second
  g.kLoad = Math.min(10, 3 + 3 * rel) // extra knee give while taking the weight
  g.kOff = Math.min(42, 26 + 8 * rel) // knee bend at toe-off
  g.h0 = designHeight(g, 0)
  g.hMid = designHeight(g, 0.3)
  stanceFoot(g, WALK_DUTY, designHeight(g, 0.1), TO)
  g.xTo = TO.x
  g.liftTo = TO.ay
  g.pTo = -TO.pitch
  return g
}

const strike = (u) => STRIKE * (1 - smooth(u / 0.07))

// Hip height the supporting leg gives from heel strike to mid-stance.
function designHeight(g, u) {
  const k = CONTACT_KNEE + g.kLoad * Math.sin((Math.PI * Math.min(u, 0.3)) / 0.3)
  const x = g.a - (g.tr * u) / WALK_DUTY
  const d = legLen(k)
  return HEEL * Math.sin(strike(u) * DEG) + Math.sqrt(Math.max(0.01, d * d - x * x))
}

/** Hip-joint height above the ankles' resting height at this point of the cycle. */
export function walkHeight(g, phase) {
  const u = phase % 0.5 // the leg that struck last carries the body
  if (u <= 0.3) return designHeight(g, u)
  return g.hMid - (g.hMid - g.h0) * smooth((u - 0.3) / 0.2) // falls onto the next step
}

// Planted foot: the ankle stays put on the ground (so it moves back under the hip at
// body speed); late in stance the heel lifts just enough for the leg to still reach.
function stanceFoot(g, u, h, out) {
  const xf = g.a - (g.tr * u) / WALK_DUTY
  const hs = strike(u)
  const ay0 = HEEL * Math.sin(hs * DEG)
  let p = 0
  if (u > 0.25) {
    const s = (u - 0.25) / (WALK_DUTY - 0.25)
    const want = legLen(3 + (g.kOff - 3) * s * s)
    if (Math.hypot(xf, h - ay0) > want) {
      let lo = 0
      let hi = 78 * DEG
      for (let i = 0; i < 9; i++) {
        p = (lo + hi) / 2
        if (Math.hypot(xf + TOE * (1 - Math.cos(p)), h - ay0 - TOE * Math.sin(p)) > want) lo = p
        else hi = p
      }
    }
  }
  out.x = xf + TOE * (1 - Math.cos(p))
  out.ay = ay0 + TOE * Math.sin(p)
  out.pitch = hs - p / DEG // + = toes up
}

/** Ankle target for a leg at cycle position `u`: x ahead of the hip, ay above the ground, sole pitch (deg). */
export function walkFoot(g, u, h, out) {
  if (u < WALK_DUTY) {
    stanceFoot(g, u, h, out)
    return
  }
  const w = (u - WALK_DUTY) / (1 - WALK_DUTY)
  const s = smooth(w)
  out.x = g.xTo + (g.a - g.xTo) * s
  out.ay = g.liftTo * (1 - smooth(w * 1.3)) + 0.05 * Math.sin(Math.PI * w) + HEEL * Math.sin(STRIKE * DEG) * s
  out.pitch = -g.pTo * (1 - smooth(w * 1.5)) + STRIKE * smooth((w - 0.5) * 2)
}

/** Two-bone leg: thigh and knee angles (deg) that put the ankle at (x, ay) under a hip at height h. */
export function solveLeg(x, ay, h, out) {
  const d = clamp(Math.hypot(x, h - ay), 0.3, LEG - 1e-4)
  const k = Math.acos(clamp((d * d - THIGH * THIGH - SHIN * SHIN) / (2 * THIGH * SHIN), -1, 1))
  out.knee = k / DEG
  out.thigh = (Math.atan2(x, h - ay) + Math.atan2(SHIN * Math.sin(k), THIGH + SHIN * Math.cos(k))) / DEG
}
