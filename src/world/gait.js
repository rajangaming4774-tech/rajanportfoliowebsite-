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

// ---------------------------------------------------------------------------------
// Running, from running-gait kinematics (Novacheck 1998 "The biomechanics of running";
// physio-pedia "Running biomechanics"):
//   - ~170-180 steps/min; the foot is on the ground for under a fifth of the cycle and
//     both feet are off the ground in between (the flight phase)
//   - the foot lands nearly flat, just ahead of the hip (not far out in front); the knee
//     gives to ~45° at mid-stance, then the heel peels up and the foot pushes off from
//     the ball of the foot well behind the body, the knee almost straight again
//   - early swing: the heel kicks up towards the buttock (knee ~110-120°) while the thigh
//     comes through; late swing: the knee drives forward and up (thigh ~55°), the shank
//     swings out and the leg reaches down to land
//   - the body is lowest at mid-stance and rises like a thrown ball through the flight
// `u` is a leg's position in its own cycle (0 = touch-down, g.duty = toe-off).

const G = 9.8
const RUN_H0 = 0.765 // hip height above the ankles' rest height at touch-down / toe-off
const RUN_DIP = 0.015 // extra drop at mid-stance
const RUN_LAND_PITCH = 6 // sole a touch toes-up as the foot lands (midfoot strike)
const RUN_HEEL_OFF = 35 // sole angle when the toes leave the ground, degrees

// Swing keys [w, thigh, knee, ankle]: an easy jog and a fast run; mixed by pace.
// Angles in degrees: thigh + = forward, knee + = bent, ankle + = toes up (relative to the shin).
const JOG_SWING = [
  [0.18, -12, 55, -12],
  [0.4, 6, 88, -6],
  [0.62, 30, 78, 4],
  [0.8, 36, 46, 5],
  [0.93, 30, 24, 3],
]
const FAST_SWING = [
  [0.18, -16, 78, -18],
  [0.38, 8, 118, -10],
  [0.6, 48, 102, 4],
  [0.78, 57, 56, 8],
  [0.92, 40, 24, 5],
]

const RUN_TMP = { x: 0, ay: 0, pitch: 0, thigh: 0, knee: 0 }

/** Step geometry for a running speed (m/s at the model's own size). Fills `g`. */
export function runParams(rel, g) {
  g.rate = 1.3 + 0.03 * rel // strides per second (~180 steps/min at 6.5 m/s)
  const want = clamp(0.3 + 0.07 * rel, 0.5, 0.76) // ground the body covers over a planted foot
  g.duty = rel > 0.05 ? clamp((want * g.rate) / rel, 0.15, 0.4) : 0.4
  g.len = rel > 0.05 ? (rel * g.duty) / g.rate : 0 // exactly what the body covers: no foot slide
  g.land = clamp(0.2 + 0.016 * rel, 0.2, 0.31) * Math.min(1, g.len / 0.5) // ankle ahead of the hip at touch-down
  const tf = (0.5 - g.duty) / Math.max(g.rate, 0.5) // flight time
  g.rise = Math.min(0.06, (G * tf * tf) / 8)
  g.q = clamp((rel - 2.5) / 4, 0, 1) // jog → fast run
  // The swing has to start and end exactly where the stance leg leaves off / picks up.
  runStance(g, g.duty, RUN_TMP)
  g.offThigh = RUN_TMP.thigh
  g.offKnee = RUN_TMP.knee
  g.offAnkle = RUN_TMP.knee - RUN_TMP.thigh + RUN_TMP.pitch
  runStance(g, 0, RUN_TMP)
  g.landThigh = RUN_TMP.thigh
  g.landKnee = RUN_TMP.knee
  g.landAnkle = RUN_TMP.knee - RUN_TMP.thigh + RUN_TMP.pitch
  return g
}

/** Hip-joint height above the ankles' resting height at this point of the run cycle. */
export function runHeight(g, phase) {
  const s = phase % 0.5 // the leg that touched down last
  if (s < g.duty) return RUN_H0 - RUN_DIP * Math.sin((Math.PI * s) / g.duty)
  const f = (s - g.duty) / (0.5 - g.duty)
  return RUN_H0 + g.rise * 4 * f * (1 - f)
}

// Planted foot: the ball of the foot stays put while the body passes over it; late in
// the stance the heel lifts and the foot rolls over the ball until the toes leave.
function runStance(g, u, out) {
  const s = g.duty > 0 ? u / g.duty : 0
  const p = RUN_HEEL_OFF * smooth((s - 0.45) / 0.55) * DEG
  const ball = g.land + TOE - g.len * s
  out.x = ball - TOE * Math.cos(p)
  out.ay = TOE * Math.sin(p)
  out.pitch = RUN_LAND_PITCH * (1 - smooth(s / 0.2)) - p / DEG
  solveLeg(out.x, out.ay, RUN_H0 - RUN_DIP * Math.sin(Math.PI * s), out)
}

/**
 * Running leg at cycle position `u`. Fills out.thigh / out.knee (deg), out.foot (the
 * ankle bone's angle, + = toes up), out.lift (ankle above its rest height while planted)
 * and out.stance.
 */
export function runLeg(g, u, out) {
  if (u < g.duty) {
    runStance(g, u, out)
    out.foot = out.knee - out.thigh + out.pitch
    out.lift = out.ay
    out.stance = true
    return
  }
  out.stance = false
  out.lift = 0
  const w = (u - g.duty) / (1 - g.duty)
  // Keys: toe-off, the mid-swing poses (jog ↔ fast), touch-down.
  let i = 0
  while (i < JOG_SWING.length && swingKey(g, i, 0) <= w) i++
  // segment between key i-1 and key i (keys -1 and N are toe-off and touch-down)
  for (let c = 1; c <= 3; c++) {
    const w0 = swingKey(g, i - 1, 0)
    const w1 = swingKey(g, i, 0)
    const p0 = swingKey(g, i - 1, c)
    const p1 = swingKey(g, i, c)
    const m0 = slope(g, i - 1, c)
    const m1 = slope(g, i, c)
    const h = w1 - w0
    const t = h > 0 ? (w - w0) / h : 0
    const t2 = t * t
    const t3 = t2 * t
    const v = (2 * t3 - 3 * t2 + 1) * p0 + (t3 - 2 * t2 + t) * h * m0 + (-2 * t3 + 3 * t2) * p1 + (t3 - t2) * h * m1
    if (c === 1) out.thigh = v
    else if (c === 2) out.knee = Math.max(0, v)
    else out.foot = v
  }
}

// Key `i` of the swing (-1 = toe-off, N = touch-down), component c: 0 w, 1 thigh, 2 knee, 3 ankle.
function swingKey(g, i, c) {
  const n = JOG_SWING.length
  if (i < 0) return [0, g.offThigh, g.offKnee, g.offAnkle][c]
  if (i >= n) return [1, g.landThigh, g.landKnee, g.landAnkle][c]
  const a = JOG_SWING[i][c]
  return a + (FAST_SWING[i][c] - a) * g.q
}

// Catmull-Rom style slope at key i (one-sided at the ends), for a smooth C1 swing.
function slope(g, i, c) {
  const n = JOG_SWING.length
  const lo = Math.max(-1, i - 1)
  const hi = Math.min(n, i + 1)
  const dw = swingKey(g, hi, 0) - swingKey(g, lo, 0)
  return dw > 0 ? (swingKey(g, hi, c) - swingKey(g, lo, c)) / dw : 0
}
