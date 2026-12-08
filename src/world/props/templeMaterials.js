// Weathering for the temple GLB. The model has flat-colour materials and no UVs, so the
// surface detail is generated in the shader from world position: plaster grain, sun-faded
// paint, rain streaks down the walls, soot under the ledges, dust on top of them, coursed
// granite blocks with mortar joints, and paving slabs. A small bump from the same pattern
// lets the sun pick the grain out.

const KIND = {
  blue: 'paint', green: 'paint', orange: 'paint', pink: 'paint', teal: 'paint', yellow: 'paint', skin: 'paint',
  red: 'paint', cornice: 'paint', white: 'paint', stucco: 'paint',
  granite: 'stone', graniteD: 'stone',
  paving: 'paving',
}

const COMMON = /* glsl */ `
varying vec3 vTWorld;
varying vec3 vTNormal;
float tHash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float tNoise(vec3 x) {
  vec3 i = floor(x); vec3 f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(tHash(i), tHash(i + vec3(1, 0, 0)), f.x), mix(tHash(i + vec3(0, 1, 0)), tHash(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(tHash(i + vec3(0, 0, 1)), tHash(i + vec3(1, 0, 1)), f.x), mix(tHash(i + vec3(0, 1, 1)), tHash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float tFbm(vec3 p) { return tNoise(p) * 0.55 + tNoise(p * 2.13 + 7.1) * 0.3 + tNoise(p * 4.7 + 3.3) * 0.15; }
`

// Shared: streaks, soot and dust. Sets tH (bump height) and tRough.
const WEATHER = /* glsl */ `
  vec3 tp = vTWorld;
  vec3 tn = normalize(vTNormal);
  float tWall = 1.0 - abs(tn.y);
  float tDetail = clamp(1.0 - length(fwidth(tp)) * 5.0, 0.0, 1.0); // fade fine detail with distance
  float tGrain = tFbm(tp * 9.0);
  float tStreak = tNoise(vec3(tp.x * 3.1 + tp.z * 2.3, tp.y * 0.33, tp.z * 3.1 - tp.x * 1.7));
  float tGrime = smoothstep(0.42, 0.85, tStreak) * tWall * 0.42;
  float tUnder = smoothstep(-0.15, -0.9, tn.y) * 0.4;
  float tSplash = (1.0 - smoothstep(0.0, 2.0, tp.y)) * (0.12 + 0.3 * tStreak) * tWall;
  float tDust = smoothstep(0.55, 0.95, tn.y) * (0.1 + 0.2 * tNoise(tp * 1.7));
  float tH = tGrain;
  float tRough = 0.0;
  vec3 tc = diffuseColor.rgb;
`

const BODY = {
  paint: /* glsl */ `
    float tFade = tFbm(tp * 0.55 + 11.0);
    float tl = dot(tc, vec3(0.3, 0.59, 0.11));
    tc = mix(tc, vec3(tl) * 1.05 + 0.03, tFade * 0.3);          // sun-bleached patches
    tc *= 0.9 + mix(0.1, tGrain * 0.2, tDetail);                 // plaster grain
    float tChip = smoothstep(0.74, 0.8, tFbm(tp * 2.6 + 31.0)) * tDetail * tWall;
    tc = mix(tc, vec3(0.78, 0.74, 0.66), tChip * 0.55);          // flaked paint showing the lime plaster
    tH -= tChip * 0.6;
    tRough = 0.12 + tGrain * 0.12;
  `,
  stone: /* glsl */ `
    float tu = abs(tn.x) > abs(tn.z) ? tp.z : tp.x;
    float tRow = floor(tp.y / 0.45);
    tu += mod(tRow, 2.0) * 0.45;
    vec2 tCell = vec2(floor(tu / 0.9), tRow);
    vec2 tj = abs(vec2(fract(tu / 0.9), fract(tp.y / 0.45)) - 0.5) * 2.0;
    float tJoint = smoothstep(0.93, 0.985, max(tj.x, tj.y * 1.0)) * tWall * tDetail;
    float tTint = tHash(vec3(tCell, 3.0));
    float tSpeck = tNoise(tp * 34.0) * tDetail;
    tc *= 0.8 + tTint * 0.22 + tSpeck * 0.16;
    tc = mix(tc, tc * vec3(1.06, 1.0, 0.92), tFbm(tp * 0.8));     // warm lichen-ish drift
    tc = mix(tc, tc * 0.32, tJoint);
    tH = tSpeck * 0.6 - tJoint * 1.6;
    tRough = 0.05 - tSpeck * 0.12;
  `,
  paving: /* glsl */ `
    vec2 tq = tp.xz / 1.1;
    vec2 tCell = floor(tq);
    vec2 tj = abs(fract(tq) - 0.5) * 2.0;
    float tJoint = smoothstep(0.95, 0.99, max(tj.x, tj.y)) * tDetail;
    tc *= 0.84 + tHash(vec3(tCell, 9.0)) * 0.18 + mix(0.05, tGrain * 0.12, tDetail);
    tc = mix(tc, tc * 0.4, tJoint);
    tc = mix(tc, tc * 0.72, smoothstep(0.55, 0.8, tFbm(tp * 0.35 + 5.0)) * 0.6);   // worn, darker patches
    tH = tGrain * 0.5 - tJoint * 1.4;
    tDust = 0.0; tSplash = 0.0;
    tRough = 0.0;
  `,
}

const FINISH = /* glsl */ `
  tc = mix(tc, tc * vec3(0.4, 0.36, 0.32), clamp(tGrime + tUnder + tSplash, 0.0, 0.72));
  tc = mix(tc, vec3(0.6, 0.58, 0.53), tDust);
  diffuseColor.rgb = tc;
`

const BUMP = /* glsl */ `
  {
    float tBump = 0.012 * tDetail;
    vec3 tSx = dFdx(-vViewPosition); vec3 tSy = dFdy(-vViewPosition);
    vec3 tR1 = cross(tSy, normal); vec3 tR2 = cross(normal, tSx);
    float tDet = dot(tSx, tR1);
    vec3 tGrad = sign(tDet) * (dFdx(tH) * tBump * tR1 + dFdy(tH) * tBump * tR2);
    normal = normalize(abs(tDet) * normal - tGrad);
  }
`

export function weatherTemple(root) {
  root.traverse((o) => {
    const m = o.isMesh && o.material
    if (!m || m.userData.weathered) return
    const kind = KIND[m.name]
    if (!kind) return
    m.userData.weathered = true
    m.onBeforeCompile = (shader) => {
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vTWorld;\nvarying vec3 vTNormal;')
        .replace(
          '#include <begin_vertex>',
          '#include <begin_vertex>\nvTWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;\nvTNormal = mat3(modelMatrix) * objectNormal;',
        )
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\n' + COMMON)
        .replace('#include <color_fragment>', '#include <color_fragment>\n' + WEATHER + BODY[kind] + FINISH)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = clamp(roughnessFactor + tRough, 0.3, 1.0);')
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + BUMP)
    }
    m.customProgramCacheKey = () => 'temple-' + kind
    m.needsUpdate = true
  })
}
