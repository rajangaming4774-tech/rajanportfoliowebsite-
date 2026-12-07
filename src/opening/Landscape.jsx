import { useLayoutEffect, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Sky } from '@react-three/drei'
import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DodecahedronGeometry,
  DoubleSide,
  Matrix4,
  MeshStandardMaterial,
  Quaternion,
  Vector3,
} from 'three'
import { createKit } from '../world/props/kit'
import { SEGMENTS, SIZE, noise, roadInfo, ROAD, ROAD_HALF_WIDTH, smooth } from './terrain'
import { HALF, SHOT, STEP, SUN_DIR, distToShot, groundY, heightGrid, slopeFromGrid } from './ground'

// The cinematic opening's landscape: a golden-hour valley. Terrain is one mesh with
// vertex colours; grass, trees and rocks are instanced (a handful of draw calls for
// tens of thousands of objects) and sway in a shared wind computed in the vertex shader.

/* ---------- terrain ---------- */

const C = (hex) => new Color(hex)
const GRASS = [C('#6f7a35'), C('#8a8a3e'), C('#a08f4c'), C('#5f6e33')]
const DRY = C('#b39a5e')
const DIRT = C('#8a6a45')
const RUT = C('#6a5034')
const ROCK = C('#6f665a')
const ROCK2 = C('#857a6a')
const SNOW = C('#ece6dc')

function buildTerrain() {
  const { n, h } = heightGrid()
  const pos = new Float32Array(n * n * 3)
  const col = new Float32Array(n * n * 3)
  const c = new Color()
  for (let iz = 0; iz < n; iz++) {
    for (let ix = 0; ix < n; ix++) {
      const i = iz * n + ix
      const x = -HALF + ix * STEP
      const z = -HALF + iz * STEP
      const y = h[i]
      pos[i * 3] = x
      pos[i * 3 + 1] = y
      pos[i * 3 + 2] = z
      // grass, varied by large and small noise, golden dry patches
      const v = noise.fbm(x * 0.02, z * 0.02, 3) * 0.5 + 0.5
      c.copy(GRASS[Math.floor(v * 3.99)]).lerp(GRASS[(Math.floor(v * 3.99) + 1) % 4], (v * 4) % 1)
      c.lerp(DRY, smooth(0.1, 0.6, noise.fbm(x * 0.008 + 9, z * 0.008, 3)) * 0.7)
      // rock on steep slopes, snow on high peaks
      const s = slopeFromGrid(x, z)
      const rock = smooth(0.35, 0.6, s)
      if (rock > 0) c.lerp(noise.simplex(x * 0.08, z * 0.08) > 0 ? ROCK : ROCK2, rock)
      const snow = smooth(78, 105, y + noise.simplex(x * 0.05, z * 0.05) * 8) * (1 - smooth(0.6, 0.85, s))
      if (snow > 0) c.lerp(SNOW, snow)
      // the dirt road, with darker wheel ruts
      const { d } = roadInfo(x, z)
      if (d < ROAD_HALF_WIDTH + 1.2) {
        const k = 1 - smooth(ROAD_HALF_WIDTH - 0.4, ROAD_HALF_WIDTH + 1.2, d)
        c.lerp(Math.abs(d - 1.1) < 0.35 ? RUT : DIRT, k)
      }
      // subtle per-vertex value noise so it doesn't look painted
      const j = 0.92 + noise.simplex(x * 0.4, z * 0.4) * 0.08
      col[i * 3] = c.r * j
      col[i * 3 + 1] = c.g * j
      col[i * 3 + 2] = c.b * j
    }
  }
  const idx = new Uint32Array(SEGMENTS * SEGMENTS * 6)
  let k = 0
  for (let iz = 0; iz < SEGMENTS; iz++) {
    for (let ix = 0; ix < SEGMENTS; ix++) {
      const a = iz * n + ix
      const b = a + 1
      const d = a + n
      const e = d + 1
      idx[k++] = a
      idx[k++] = d
      idx[k++] = b
      idx[k++] = b
      idx[k++] = d
      idx[k++] = e
    }
  }
  const g = new BufferGeometry()
  g.setAttribute('position', new BufferAttribute(pos, 3))
  g.setAttribute('color', new BufferAttribute(col, 3))
  g.setIndex(new BufferAttribute(idx, 1))
  g.computeVertexNormals()
  return g
}

/* ---------- wind ---------- */

const wind = { uTime: { value: 0 } }

// Bends an instanced mesh in world space: the higher a vertex is in its own model
// (position.y, 0 at the base), the more it moves; gusts roll across the landscape.
function windy(material, amp, stiff = 2, thin = false) {
  material.onBeforeCompile = (shader) => {
    shader.uniforms.uTime = wind.uTime
    // Thin blades are lit the same on both faces (three.js would shade the back face as
    // if it pointed away from the light, turning half the meadow black against the sun).
    if (thin) {
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <normal_fragment_begin>',
        '#include <normal_fragment_begin>\n  normal = normalize( vNormal );',
      )
    }
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float uTime;')
      .replace(
        '#include <project_vertex>',
        `vec4 mvPosition = vec4( transformed, 1.0 );
#ifdef USE_INSTANCING
  mvPosition = instanceMatrix * mvPosition;
#endif
  float bend = pow( max( position.y, 0.0 ), ${stiff.toFixed(1)} );
  vec2 wp = mvPosition.xz;
  float gust = 0.55 + 0.45 * sin( uTime * 0.45 + wp.x * 0.018 + wp.y * 0.012 );
  float w = ( sin( uTime * 1.6 + wp.x * 0.11 + wp.y * 0.08 ) * 0.55 + sin( uTime * 3.4 + wp.x * 0.47 - wp.y * 0.31 ) * 0.2 + 0.45 ) * gust;
  mvPosition.x += w * bend * ${amp.toFixed(3)};
  mvPosition.z -= w * bend * ${(amp * 0.5).toFixed(3)};
  mvPosition = modelViewMatrix * mvPosition;
  gl_Position = projectionMatrix * mvPosition;`,
      )
  }
  material.customProgramCacheKey = () => `windy-${amp}-${stiff}-${thin}`
  return material
}

/* ---------- grass ---------- */

function bladeGeometry() {
  const segs = 2
  const pos = []
  const col = []
  const nor = []
  const idx = []
  for (let i = 0; i <= segs; i++) {
    const t = i / segs
    const w = 0.032 * (1 - t) + 0.003
    const lean = t * t * 0.18
    pos.push(-w, t, lean, w, t, lean)
    const shade = 0.62 + 0.38 * t
    col.push(shade, shade, shade, shade, shade, shade)
    nor.push(0, 1, 0, 0, 1, 0)
    if (i < segs) {
      const a = i * 2
      idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2)
    }
  }
  const g = new BufferGeometry()
  g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3))
  g.setAttribute('color', new BufferAttribute(new Float32Array(col), 3))
  g.setAttribute('normal', new BufferAttribute(new Float32Array(nor), 3))
  g.setIndex(idx)
  return g
}

const GRASS_TINTS = ['#a3a64e', '#b9ab58', '#d0b366', '#94a04a', '#c6b672', '#aaa04a', '#c9a35a'].map(C)

function Grass({ count }) {
  const ref = useRef()
  const geometry = useMemo(() => bladeGeometry(), [])
  const material = useMemo(
    () => windy(new MeshStandardMaterial({ vertexColors: true, side: DoubleSide, roughness: 0.85 }), 0.22, 2, true),
    [],
  )
  useLayoutEffect(() => {
    const mesh = ref.current
    const rand = noise.rand
    const m = new Matrix4()
    const q = new Quaternion()
    const s = new Vector3()
    const p = new Vector3()
    const up = new Vector3(0, 1, 0)
    const c = new Color()
    let placed = 0
    let tries = 0
    while (placed < count && tries < count * 6) {
      tries++
      // denser near the ridge and the camera's path, thinning out with distance
      const r = Math.sqrt(rand()) * 60
      const a = rand() * Math.PI * 2
      const x = Math.cos(a) * r
      const z = Math.sin(a) * r * 1.15 + 2
      if (rand() > Math.exp(-r / 32)) continue
      if (roadInfo(x, z).d < ROAD_HALF_WIDTH + 0.2) continue
      if (slopeFromGrid(x, z) > 0.55) continue
      const [ex, ez] = SHOT[SHOT.length - 1]
      const nearCam = Math.hypot(x - ex, z - ez)
      if (nearCam < 1.2) continue
      // knee-high meadow, cropped short where Rajan stands and in front of the lens
      const crop = Math.min(1, Math.min(Math.hypot(x, z) / 5, nearCam / 4, distToShot(x, z) / 3) + 0.15)
      const tall = (0.32 + rand() * 0.5 * (0.6 + 0.4 * (noise.fbm(x * 0.05, z * 0.05, 2) * 0.5 + 0.5))) * crop
      p.set(x, groundY(x, z) - 0.02, z)
      q.setFromAxisAngle(up, rand() * Math.PI * 2)
      s.set(0.8 + rand() * 0.6, tall, 1)
      mesh.setMatrixAt(placed, m.compose(p, q, s))
      c.copy(GRASS_TINTS[Math.floor(rand() * GRASS_TINTS.length)]).multiplyScalar(0.85 + rand() * 0.3)
      mesh.setColorAt(placed, c)
      placed++
    }
    mesh.count = placed
    mesh.instanceMatrix.needsUpdate = true
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true
    mesh.computeBoundingSphere()
  }, [count])
  return <instancedMesh ref={ref} args={[geometry, material, count]} receiveShadow frustumCulled={false} />
}

/* ---------- trees, rocks ---------- */

function conifer(tiers = 7) {
  const k = createKit()
  k.cyl('#4a3626', [0.03, 0.045, 0.3, 6], [0, 0.15, 0])
  for (let i = 0; i < tiers; i++) {
    const t = i / (tiers - 1)
    const r = 0.27 * (1 - t * 0.85) + 0.02
    const y = 0.2 + t * 0.72
    const shade = ['#2a4227', '#2f4a2b', '#34502e', '#395632', '#3d5b35', '#426039', '#46643c'][Math.round(t * 6)]
    // each tier a wide shallow cone, turned so the facets don't line up
    k.cone(shade, [r, (0.26 - t * 0.08) * (7 / tiers), tiers > 4 ? 8 : 6, 1, true], [0, y, 0], { r: [0, i * 0.7, 0] })
  }
  k.cone('#48663e', [0.03, 0.12, 6], [0, 0.98, 0])
  return k.build().solid
}

function broadleaf() {
  const k = createKit()
  k.cyl('#544030', [0.04, 0.06, 0.5, 6], [0, 0.25, 0])
  k.ico('#4f5c2b', [0.3, 1], [0, 0.66, 0])
  k.ico('#5a6530', [0.23, 1], [0.2, 0.58, 0.08])
  k.ico('#48552a', [0.24, 1], [-0.17, 0.6, -0.07])
  k.ico('#56622e', [0.2, 1], [0.02, 0.84, 0.05])
  return k.build().solid
}

function scatter(count, accept, rand) {
  const out = []
  let tries = 0
  while (out.length < count && tries < count * 40) {
    tries++
    const x = (rand() - 0.5) * (SIZE - 40)
    const z = (rand() - 0.5) * (SIZE - 40)
    if (accept(x, z)) out.push([x, z])
  }
  return out
}

// Plant one instanced tree mesh: random height, width and turn per spot.
function fillTrees(mesh, list, hMin, hMax) {
  const rand = noise.rand
  const m = new Matrix4()
  const q = new Quaternion()
  const s = new Vector3()
  const p = new Vector3()
  const up = new Vector3(0, 1, 0)
  const c = new Color()
  list.forEach(([x, z], i) => {
    const h = hMin + rand() * (hMax - hMin)
    p.set(x, groundY(x, z) - 0.15, z)
    q.setFromAxisAngle(up, rand() * Math.PI * 2)
    s.set(h * (0.8 + rand() * 0.3), h, h * (0.8 + rand() * 0.3))
    mesh.setMatrixAt(i, m.compose(p, q, s))
    mesh.setColorAt(i, c.setScalar(0.8 + rand() * 0.35))
  })
  mesh.count = list.length
  mesh.instanceMatrix.needsUpdate = true
  mesh.instanceColor.needsUpdate = true
  mesh.computeBoundingSphere()
}

function Trees() {
  const conRef = useRef()
  const farRef = useRef()
  const leafRef = useRef()
  const conGeo = useMemo(() => conifer(), [])
  const farGeo = useMemo(() => conifer(4), []) // distant trees: a lighter model
  const leafGeo = useMemo(() => broadleaf(), [])
  const conMat = useMemo(() => windy(new MeshStandardMaterial({ vertexColors: true, roughness: 0.9 }), 0.35, 3), [])
  const leafMat = useMemo(() => windy(new MeshStandardMaterial({ vertexColors: true, roughness: 0.9 }), 0.28, 3), [])
  const spots = useMemo(() => {
    const rand = noise.rand
    const forest = (x, z) => noise.fbm(x * 0.012 + 40, z * 0.012 - 20, 4)
    const ok = (x, z) => {
      const r = Math.hypot(x, z)
      if (r < 34 || r > 260) return false
      if (r < 80 && distToShot(x, z) < 12) return false
      // the view from the ridge down the valley (west) stays open in the foreground
      if (z < 10 && z > -70 && Math.abs(x + z * 0.06) < 22) return false
      if (roadInfo(x, z).d < ROAD_HALF_WIDTH + 4) return false
      if (slopeFromGrid(x, z) > 0.5) return false
      return groundY(x, z) < 55
    }
    const all = scatter(1400, (x, z) => ok(x, z) && forest(x, z) > 0.05, rand)
    return {
      // only trees inside the sun's shadow area cast shadows; the rest skip the shadow pass
      conifers: all.filter(([x, z]) => Math.hypot(x, z) < 75),
      farConifers: all.filter(([x, z]) => Math.hypot(x, z) >= 75),
      broad: scatter(260, (x, z) => ok(x, z) && forest(x, z) < 0.05 && forest(x, z) > -0.25 && groundY(x, z) < 6, rand),
    }
  }, [])
  useLayoutEffect(() => {
    fillTrees(conRef.current, spots.conifers, 9, 19)
    fillTrees(farRef.current, spots.farConifers, 9, 19)
    fillTrees(leafRef.current, spots.broad, 6, 11)
  }, [spots])
  return (
    <>
      <instancedMesh ref={conRef} args={[conGeo, conMat, spots.conifers.length]} castShadow receiveShadow />
      <instancedMesh ref={farRef} args={[farGeo, conMat, spots.farConifers.length]} />
      <instancedMesh ref={leafRef} args={[leafGeo, leafMat, spots.broad.length]} castShadow receiveShadow />
    </>
  )
}

function Rocks() {
  const ref = useRef()
  const geo = useMemo(() => new DodecahedronGeometry(1, 0), [])
  const mat = useMemo(() => new MeshStandardMaterial({ color: '#7a7064', roughness: 0.95, flatShading: true }), [])
  const spots = useMemo(
    () => scatter(220, (x, z) => Math.hypot(x, z) > 6 && Math.hypot(x, z) < 200 && roadInfo(x, z).d > ROAD_HALF_WIDTH + 1.5, noise.rand),
    [],
  )
  useLayoutEffect(() => {
    const rand = noise.rand
    const mesh = ref.current
    const m = new Matrix4()
    const q = new Quaternion()
    const s = new Vector3()
    const p = new Vector3()
    const c = new Color()
    spots.forEach(([x, z], i) => {
      const r = 0.3 + rand() ** 2.5 * 2.4
      p.set(x, groundY(x, z) - r * 0.35, z)
      q.set(rand() - 0.5, rand() - 0.5, rand() - 0.5, rand()).normalize()
      s.set(r * (0.9 + rand() * 0.5), r * (0.55 + rand() * 0.35), r * (0.9 + rand() * 0.5))
      mesh.setMatrixAt(i, m.compose(p, q, s))
      mesh.setColorAt(i, c.setScalar(0.75 + rand() * 0.4))
    })
    mesh.instanceMatrix.needsUpdate = true
    mesh.instanceColor.needsUpdate = true
    mesh.computeBoundingSphere()
  }, [spots])
  return <instancedMesh ref={ref} args={[geo, mat, spots.length]} castShadow receiveShadow />
}

/* ---------- a ranch fence along the road below the ridge ---------- */

function buildFence() {
  const k = createKit()
  const posts = []
  for (let i = 1; i < 6; i++) {
    const [ax, az] = ROAD[i]
    const [bx, bz] = ROAD[i + 1]
    const len = Math.hypot(bx - ax, bz - az)
    const nx = -(bz - az) / len
    const nz = (bx - ax) / len
    for (let t = 0; t < len; t += 3.2) {
      const x = ax + ((bx - ax) * t) / len + nx * (ROAD_HALF_WIDTH + 1.6)
      const z = az + ((bz - az) * t) / len + nz * (ROAD_HALF_WIDTH + 1.6)
      posts.push([x, groundY(x, z), z])
    }
  }
  posts.forEach(([x, y, z], i) => {
    k.box('#5b4632', [0.13, 1.25, 0.13], [x, y + 0.55, z], { r: [0, i * 0.37, (i % 3) * 0.02 - 0.02] })
    const nxt = posts[i + 1]
    if (!nxt) return
    const [x2, y2, z2] = nxt
    const len = Math.hypot(x2 - x, z2 - z)
    if (len > 4) return
    const yaw = Math.atan2(x2 - x, z2 - z)
    const pitch = Math.atan2(y2 - y, len)
    for (const hgt of [0.55, 0.95]) {
      k.box('#6b5440', [0.06, 0.09, len], [(x + x2) / 2, (y + y2) / 2 + hgt, (z + z2) / 2], { r: [-pitch, yaw, 0], order: 'YXZ' })
    }
  })
  return k.build().solid
}

function Fence() {
  const geo = useMemo(() => buildFence(), [])
  const mat = useMemo(() => new MeshStandardMaterial({ vertexColors: true, roughness: 0.95 }), [])
  return <mesh geometry={geo} material={mat} castShadow receiveShadow />
}

/* ---------- the whole landscape ---------- */

export default function Landscape({ quality = 'high' }) {
  const terrain = useMemo(() => buildTerrain(), [])
  const terrainMat = useMemo(() => new MeshStandardMaterial({ vertexColors: true, roughness: 0.97 }), [])
  const sunPos = useMemo(() => SUN_DIR.clone().multiplyScalar(4000).toArray(), [])
  const light = useRef()
  useLayoutEffect(() => {
    const l = light.current
    l.target.position.set(0, groundY(0, 0), -6)
    l.target.updateMatrixWorld()
  }, [])
  useFrame((_, dt) => {
    wind.uTime.value += Math.min(dt, 0.05)
  })
  const ground = groundY(0, 0)
  return (
    <>
      <color attach="background" args={['#e7b487']} />
      <fogExp2 attach="fog" args={['#e2b58e', 0.0031]} />
      <Sky distance={4500} sunPosition={sunPos} turbidity={7} rayleigh={2.2} mieCoefficient={0.006} mieDirectionalG={0.92} />
      <hemisphereLight args={['#fbdcb5', '#5a4a34', 1.05]} />
      <directionalLight
        ref={light}
        position={[SUN_DIR.x * 140, ground + SUN_DIR.y * 140 + 18, SUN_DIR.z * 140]}
        color="#ffbf80"
        intensity={3.4}
        castShadow
        shadow-mapSize={quality === 'high' ? [2048, 2048] : [1024, 1024]}
        shadow-camera-left={-60}
        shadow-camera-right={60}
        shadow-camera-top={60}
        shadow-camera-bottom={-60}
        shadow-camera-near={1}
        shadow-camera-far={400}
        shadow-bias={-0.0004}
        shadow-normalBias={0.03}
      />
      <mesh geometry={terrain} material={terrainMat} receiveShadow />
      <Grass count={quality === 'high' ? 46000 : 16000} />
      <Trees />
      <Rocks />
      <Fence />
    </>
  )
}

