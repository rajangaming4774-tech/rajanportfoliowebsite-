import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Html } from '@react-three/drei'
import { CuboidCollider, RigidBody } from '@react-three/rapier'
import { AdditiveBlending, MeshStandardMaterial } from 'three'
import { BEACH_X, SEA_X, WORLD_BOUNDS, ZONES } from './zones'
import { Gopuram, Library, Lighthouse, OmrCorridor, RiponBuilding, TeaKadai } from './props/Landmarks'
import { Birds, BeachDecor, Boats, BusStop, Lamps, Palms, Roads, Shoreline, Stalls } from './props/Street'
import { DrivingCar, DrivingRickshaw, MtcBus, ParkedCar, ParkedRickshaw } from './props/Traffic'
import { Airport, Planes } from './props/Airport'
import Streetscape from './props/Streetscape'
import Ambience from './audio/Ambience'
import TrafficLights from './props/TrafficLights'
import People from './props/People'

// Stylised low-poly Chennai in natural daylight. Landmarks, street furniture and traffic
// live in ./props (merged, vertex-coloured meshes to keep draw calls low);
// ./audio adds the WebAudio ambience and its mute button.

const COLORS = {
  ground: '#9b8f78',
  sand: '#e3d3a8',
  sea: '#1f86a6',
}

export default function CityMap() {
  return (
    <>
      <Ground />
      <Streetscape />
      <Roads />
      <Lamps />
      <TrafficLights />
      <Palms />

      <Airport position={[8, 0, -56]} />
      <Planes />
      <RiponBuilding position={[-49, 0, -36]} />
      <Gopuram at={[21, 0, 16]} />
      <TeaKadai at={[9, 0, 9]} rot={Math.PI / 2} />
      <BusStop at={[5.4, 0, 8]} rot={-Math.PI / 2} />
      <Library position={[-24, 0, 11]} />
      <OmrCorridor position={[14, 0, 50]} />
      <Lighthouse position={[43, 0, -1]} />

      <BeachDecor />
      <Stalls />
      <Boats />
      <Shoreline />

      <MtcBus livery="ordinary" start={8} />
      <MtcBus livery="deluxe" start={90} speed={6} />
      <DrivingRickshaw loop="city" start={50} />
      <DrivingRickshaw loop="south" reverse speed={5} />
      <DrivingCar kind="silver" loop="city" start={30} speed={7.5} />
      <DrivingCar kind="red" loop="city" start={120} speed={7} />
      <DrivingCar kind="taxi" loop="south" start={20} reverse speed={6} />
      <ParkedCar kind="blue" position={[-9, 0, 17]} rotation={1.5} />
      <ParkedCar kind="silver" position={[23, 0, -8]} rotation={0.1} />
      <ParkedRickshaw position={[5.6, 0, -4]} rotation={0.05} />
      <ParkedRickshaw position={[-6, 0, 8]} rotation={-1.2} />
      <ParkedRickshaw position={[24, 0, 9.5]} rotation={1.2} />
      <ParkedRickshaw position={[-6, 0, 34]} rotation={0.1} />
      <ParkedRickshaw position={[13, 0, 12.4]} rotation={2.7} />

      <Birds />

      {ZONES.map((z) => (
        <ZoneMarker key={z.id} zone={z} />
      ))}
      <People />
      <Ambience />
    </>
  )
}

/* ---------- terrain ---------- */

function Ground() {
  const { minX, maxX, minZ, maxZ } = WORLD_BOUNDS
  const cx = (minX + maxX) / 2
  const cz = (minZ + maxZ) / 2
  const hx = (maxX - minX) / 2
  const hz = (maxZ - minZ) / 2

  return (
    <>
      <RigidBody type="fixed" colliders={false}>
        <CuboidCollider args={[200, 0.5, 200]} position={[0, -0.5, 0]} />
        {/* Invisible walls at the edge of the playable area */}
        <CuboidCollider args={[0.5, 10, hz]} position={[minX, 10, cz]} />
        <CuboidCollider args={[0.5, 10, hz]} position={[maxX, 10, cz]} />
        <CuboidCollider args={[hx, 10, 0.5]} position={[cx, 10, minZ]} />
        <CuboidCollider args={[hx, 10, 0.5]} position={[cx, 10, maxZ]} />
      </RigidBody>

      <mesh rotation-x={-Math.PI / 2} position={[(minX - 80 + BEACH_X) / 2, 0, cz]} receiveShadow>
        <planeGeometry args={[BEACH_X - minX + 80, 300]} />
        <meshStandardMaterial color={COLORS.ground} roughness={1} />
      </mesh>
      <mesh rotation-x={-Math.PI / 2} position={[(BEACH_X + SEA_X) / 2 + 1, 0.005, cz]} receiveShadow>
        <planeGeometry args={[SEA_X - BEACH_X + 2, 300]} />
        <meshStandardMaterial color={COLORS.sand} roughness={1} />
      </mesh>
      <Sea />
    </>
  )
}

// The sea: a single plane whose surface is drawn in the shader. Six sine swells give
// moving normals for the sun to glint off; colour runs from shallow turquoise at the
// beach to deep blue; foam lines roll in and a lapping white edge washes the sand.
const SEA_GLSL = /* glsl */ `
uniform float uSeaTime;
uniform float uSeaShore;
varying vec3 vSeaW;
vec2 seaSlope(vec2 p, float t) {
  vec2 g = vec2(0.0); vec2 d;
  d = vec2(-0.95, 0.31); g += d * (0.060 * 0.55 * cos(dot(p, d) * 0.55 - t * 1.10));
  d = vec2(-0.80, -0.60); g += d * (0.035 * 0.93 * cos(dot(p, d) * 0.93 - t * 1.45));
  d = vec2(-0.60, 0.80); g += d * (0.020 * 1.70 * cos(dot(p, d) * 1.70 - t * 1.90));
  d = vec2(0.35, 0.94); g += d * (0.012 * 3.10 * cos(dot(p, d) * 3.10 - t * 2.60));
  d = vec2(-0.99, -0.10); g += d * (0.007 * 5.30 * cos(dot(p, d) * 5.30 - t * 3.40));
  d = vec2(-0.50, -0.86); g += d * (0.004 * 8.70 * cos(dot(p, d) * 8.70 - t * 4.30));
  return g;
}
`
const SEA_COLOR = /* glsl */ `
  float sD = vSeaW.x - uSeaShore;
  float sT = uSeaTime;
  float sWob = sin(vSeaW.z * 0.31 + sT * 0.7) * 0.6 + sin(vSeaW.z * 1.13 - sT * 0.5) * 0.25;
  float sLap = 2.6 + 1.4 * sin(sT * 0.9 + vSeaW.z * 0.17) + sWob;
  float sEdge = clamp(1.0 - sD / max(sLap, 0.01), 0.0, 1.0);
  float sPh = (sD + sWob) / 11.0 + sT * 0.16;
  float sBand = pow(clamp(sin(sPh * 6.2832) * 0.5 + 0.5, 0.0, 1.0), 14.0) * clamp(1.0 - sD / 70.0, 0.0, 1.0) * clamp(sD / 3.0, 0.0, 1.0);
  float sSp = sin(vSeaW.x * 2.1 + vSeaW.z * 1.7 + sT) * sin(vSeaW.z * 2.9 - vSeaW.x * 1.3 - sT * 1.3) * 0.5 + 0.5;
  float sFoam = clamp(sEdge * 0.9 + sBand * (0.55 + 0.45 * sSp), 0.0, 1.0);
  float sDepth = clamp(sD / 160.0, 0.0, 1.0);
  vec3 sCol = mix(vec3(0.05, 0.36, 0.38), vec3(0.008, 0.07, 0.14), pow(sDepth, 0.6));
  diffuseColor.rgb = mix(sCol, vec3(0.9, 0.93, 0.93), sFoam);
  diffuseColor.a = clamp(mix(0.78, 0.97, smoothstep(0.0, 0.25, sDepth)) + sFoam, 0.0, 1.0);
`
const SEA_NORMAL = /* glsl */ `
  {
    float sFar = clamp(1.0 - sD / 600.0, 0.0, 1.0);
    vec2 sG = seaSlope(vSeaW.xz, uSeaTime) * (1.5 * sFar + 0.25) * (1.0 - sFoam * 0.7);
    normal = normalize((viewMatrix * vec4(normalize(vec3(-sG.x, 1.0, -sG.y)), 0.0)).xyz);
  }
`
const SEA_UNIFORMS = { uSeaTime: { value: 0 }, uSeaShore: { value: SEA_X } }

function Sea() {
  const ref = useRef()
  const material = useMemo(() => {
    const m = new MeshStandardMaterial({ color: COLORS.sea, roughness: 0.16, metalness: 0.12, transparent: true, opacity: 0.92 })
    m.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, SEA_UNIFORMS)
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vSeaW;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvSeaW = (modelMatrix * vec4(transformed, 1.0)).xyz;')
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\n' + SEA_GLSL)
        .replace('#include <color_fragment>', '#include <color_fragment>\n' + SEA_COLOR)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.85, sFoam);')
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + SEA_NORMAL)
    }
    m.customProgramCacheKey = () => 'sea-waves'
    return m
  }, [])
  useFrame(({ clock }) => {
    SEA_UNIFORMS.uSeaTime.value = clock.elapsedTime
    ref.current.position.y = 0.06 + Math.sin(clock.elapsedTime * 0.8) * 0.03
  })
  return (
    <mesh ref={ref} rotation-x={-Math.PI / 2} position={[SEA_X + 100, 0.06, 5]} material={material} receiveShadow>
      <planeGeometry args={[200, 300]} />
    </mesh>
  )
}

/* ---------- zone markers ---------- */

// Signs show only at mid range: far-off ones would clutter the screen (Html draws
// through buildings), and up close the zone banner in the HUD takes over.
const SIGN_NEAR = 9
const SIGN_FAR = 38

function ZoneMarker({ zone }) {
  const ring = useRef()
  const ripple = useRef()
  const sign = useRef()
  const signVisible = useRef(null)
  useFrame(({ clock, camera }) => {
    const d = Math.hypot(camera.position.x - zone.position[0], camera.position.z - zone.position[2])
    const visible = d > SIGN_NEAR && d < SIGN_FAR
    if (sign.current && visible !== signVisible.current) {
      signVisible.current = visible
      sign.current.style.opacity = visible ? '1' : '0'
    }

    const t = clock.elapsedTime
    ring.current.material.opacity = 0.35 + Math.sin(t * 2 + zone.position[0]) * 0.15
    const p = (t * 0.5 + zone.position[2] * 0.1) % 1
    ripple.current.scale.setScalar(0.45 + p * 0.55)
    ripple.current.material.opacity = (1 - p) * 0.4
  })
  return (
    <group position={zone.position}>
      <mesh ref={ring} rotation-x={-Math.PI / 2} position={[0, 0.03, 0]}>
        <ringGeometry args={[2.2, 2.6, 48]} />
        <meshBasicMaterial color="#ffb347" transparent opacity={0.4} />
      </mesh>
      <mesh ref={ripple} rotation-x={-Math.PI / 2} position={[0, 0.035, 0]}>
        <ringGeometry args={[2.3, 2.6, 48]} />
        <meshBasicMaterial color="#ffd48a" transparent opacity={0.3} depthWrite={false} />
      </mesh>
      <mesh position={[0, 3, 0]}>
        <cylinderGeometry args={[2.4, 2.4, 6, 32, 1, true]} />
        <meshBasicMaterial color="#ffb347" transparent opacity={0.06} depthWrite={false} blending={AdditiveBlending} />
      </mesh>
      <Html position={[0, 3.6, 0]} center zIndexRange={[10, 0]} className="zone-sign-wrap">
        <div className="zone-sign" ref={sign}>
          <span className="zone-sign-label">{zone.label}</span>
          <span className="zone-sign-name">{zone.name}</span>
        </div>
      </Html>
    </group>
  )
}
