import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { CatmullRomCurve3, Vector3 } from 'three'
import Landscape from './Landscape'
import { SHOT, groundY } from './ground'
import CharacterModel from '../world/CharacterModel'
import PerfMonitor from '../world/PerfMonitor'
import './Opening.css'

// The cinematic opening: Rajan on a grassy ridge at golden hour, looking out over a
// valley and a winding dirt road towards distant mountains. The camera sweeps in from
// high behind him and settles over his shoulder; the title fades in; ENTER WORLD goes on
// into the explorable city.

const SHOT_SECONDS = 18
const reduceMotion = () => typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
const lowPower = () =>
  typeof window !== 'undefined' && (window.matchMedia('(pointer: coarse)').matches || window.innerWidth < 760)

const easeInOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2)

function CameraRig({ still, ready }) {
  const g = groundY(0, 0)
  const { path, from, to } = useMemo(
    () => ({
      // high behind-right of Rajan → sweeping down → over his right shoulder
      // heights are above the ground under each point, so the lens never dips into the hill
      path: new CatmullRomCurve3(SHOT.map(([x, z, h]) => new Vector3(x, groundY(x, z) + h, z))),
      from: new Vector3(0, g + 1.4, 0), // looking at Rajan
      to: new Vector3(4, g - 4, -45), // finally past him, down the valley towards the sun
    }),
    [g],
  )
  const look = useMemo(() => new Vector3(), [])
  const t0 = useRef(null)
  useFrame(({ clock, camera }) => {
    // hold the first frame until the scene has compiled and the curtain lifts
    if (!ready) {
      path.getPointAt(0, camera.position)
      camera.lookAt(from)
      return
    }
    t0.current ??= clock.elapsedTime
    const raw = still ? 1 : Math.min(1, (clock.elapsedTime - t0.current) / SHOT_SECONDS)
    const t = easeInOut(raw)
    path.getPointAt(t, camera.position)
    // after the move, a gentle handheld drift so the frame stays alive
    const drift = clock.elapsedTime * 0.25
    camera.position.x += Math.sin(drift) * 0.06 * raw
    camera.position.y += Math.sin(drift * 1.3) * 0.03 * raw
    look.lerpVectors(from, to, smoothstep(0.35, 1, t))
    camera.lookAt(look)
  })
  return null
}

const smoothstep = (a, b, v) => {
  const t = Math.min(1, Math.max(0, (v - a) / (b - a)))
  return t * t * (3 - 2 * t)
}

function Rajan() {
  const anim = useRef({ speed: 0, grounded: true })
  const y = groundY(0, 0)
  // facing the sunset (-z); the model origin is the capsule centre, feet 0.85 m below
  return (
    <group position={[0, y + 0.85, 0]} rotation-y={Math.PI}>
      <CharacterModel anim={anim} />
    </group>
  )
}

function Ready({ onReady }) {
  const gl = useThree((s) => s.gl)
  const scene = useThree((s) => s.scene)
  const camera = useThree((s) => s.camera)
  useEffect(() => {
    if (import.meta.env.DEV) window.__opening = { gl, scene, camera } // console inspection in dev only
    let cancelled = false
    const done = () => !cancelled && onReady()
    const id = setTimeout(() => {
      const p = gl.compileAsync ? gl.compileAsync(scene, camera) : Promise.resolve()
      p.then(done, done)
    }, 100)
    return () => {
      cancelled = true
      clearTimeout(id)
    }
  }, [gl, scene, camera, onReady])
  return null
}

export default function Opening({ onEnter }) {
  const [still] = useState(reduceMotion)
  const [quality] = useState(() => (lowPower() ? 'low' : 'high'))
  const [ready, setReady] = useState(false)
  const [leaving, setLeaving] = useState(false)
  const onReady = useCallback(() => setReady(true), [])

  // download the explorable world while the opening plays
  useEffect(() => {
    import('../world/World').catch(() => {})
  }, [])

  const enter = useCallback(() => {
    if (leaving) return
    setLeaving(true)
    setTimeout(onEnter, 900)
  }, [leaving, onEnter])

  useEffect(() => {
    const onKey = (e) => {
      // ignore a key still held from the terminal's hold-to-enter
      if (e.repeat || !ready) return
      if (e.key === 'Enter' || e.code === 'Space') {
        e.preventDefault()
        enter()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [enter, ready])

  return (
    <div className={`opening${ready ? ' is-ready' : ''}${leaving ? ' is-leaving' : ''}${still ? ' is-still' : ''}`}>
      <Canvas
        className="opening-canvas"
        shadows="percentage"
        dpr={quality === 'high' ? [1, 1.5] : [1, 1.25]}
        camera={{ fov: 38, near: 0.3, far: 5200, position: [34, 20, 30] }}
        gl={{ antialias: true, powerPreference: 'high-performance', toneMappingExposure: 1.08 }}
      >
        <PerfMonitor />
        <Suspense fallback={null}>
          <Landscape quality={quality} />
          <Rajan />
          <CameraRig still={still} ready={ready} />
          <Ready onReady={onReady} />
        </Suspense>
      </Canvas>

      <div className="opening-bars" aria-hidden="true">
        <span />
        <span />
      </div>
      <div className="opening-grade" aria-hidden="true" />

      <div className="opening-titles">
        <h1 className="opening-name">Rajan M</h1>
        <p className="opening-role">Digital Creator · Developer · Entrepreneur</p>
        <p className="opening-tag">A world of ideas. Built through code.</p>
        <button type="button" className="opening-enter" onClick={enter}>
          Enter World
        </button>
        <p className="opening-hint">press Enter</p>
      </div>

      <div className="opening-curtain" aria-hidden="true" />
    </div>
  )
}
