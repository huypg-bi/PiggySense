// Real 3D props around the flat sprite. Positions are in scene units from the pig's body centre.
import { useRef } from 'react'
import { CanvasTexture, MathUtils } from 'three'

import { useTime } from '../useTime'

const COLORS = {
  gold: '#ffcc2e',
  goldDeep: '#e89a0c',
  goldGlow: '#8a5600',
  spark: '#ffe27a',
  water: '#3fa4f4',
  waterLight: '#a9e0ff',
  waterGlow: '#0b3f7a',
}

function Cube({ position = [0, 0, 0], size, color, glow = '#000000' }) {
  return (
    <mesh position={position}>
      <boxGeometry args={Array.isArray(size) ? size : [size, size, size]} />
      <meshLambertMaterial color={color} emissive={glow} />
    </mesh>
  )
}

/** Grows its children in when a mood starts, so particle sets do not just blink into place. */
function PopIn({ children }) {
  const ref = useRef(null)
  useTime((_, delta) => {
    ref.current.scale.setScalar(MathUtils.damp(ref.current.scale.x, 1, 7, delta))
  }, 1)
  return (
    <group ref={ref} scale={0.4}>
      {children}
    </group>
  )
}

function Coin() {
  return (
    <>
      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.17, 0.17, 0.07, 10]} />
        <meshLambertMaterial color={COLORS.gold} emissive={COLORS.goldGlow} />
      </mesh>
      <Cube size={[0.07, 0.17, 0.1]} color={COLORS.goldDeep} glow={COLORS.goldGlow} />
    </>
  )
}

function Sparkle() {
  return (
    <>
      <Cube size={[0.21, 0.07, 0.07]} color={COLORS.spark} glow={COLORS.goldDeep} />
      <Cube size={[0.07, 0.21, 0.07]} color={COLORS.spark} glow={COLORS.goldDeep} />
    </>
  )
}

const ORBITERS = Array.from({ length: 10 }, (_, index) => ({
  coin: index % 3 === 0,
  phase: (index / 10) * Math.PI * 2,
  lift: ((index * 7) % 10) / 10 - 0.5,
}))

/** Coins and sparkles circling the pig; they pass behind it, which is what sells the depth. */
export function Sparkles() {
  const ref = useRef(null)
  useTime((t) => {
    ref.current.children.forEach((item, index) => {
      const { coin, phase, lift } = ORBITERS[index]
      const angle = phase + t * 0.75
      item.position.set(
        Math.cos(angle) * 1.95,
        0.2 + lift * 1.7 + Math.sin(angle + phase) * 0.28,
        Math.sin(angle) * 0.95,
      )
      if (coin) item.rotation.y = t * 3 + phase
      item.scale.setScalar(coin ? 1 : 0.55 + 0.55 * Math.abs(Math.sin(t * 3.2 + index)))
    })
  })
  return (
    <PopIn>
      <group ref={ref}>
        {ORBITERS.map((orbiter) => (
          <group key={orbiter.phase}>{orbiter.coin ? <Coin /> : <Sparkle />}</group>
        ))}
      </group>
    </PopIn>
  )
}

function Droplet() {
  return (
    <>
      <Cube position={[0, 0.11, 0]} size={0.06} color={COLORS.water} glow={COLORS.waterGlow} />
      <Cube position={[0, 0.04, 0]} size={[0.12, 0.08, 0.09]} color={COLORS.water} glow={COLORS.waterGlow} />
      <Cube position={[0, -0.05, 0]} size={[0.18, 0.1, 0.12]} color={COLORS.water} glow={COLORS.waterGlow} />
      <Cube position={[-0.04, -0.04, 0.07]} size={0.05} color={COLORS.waterLight} glow={COLORS.waterGlow} />
    </>
  )
}

// Where sweat breaks out: both temples, the brow and beside the painted drop.
const SWEAT = [
  { from: [-1.55, 0.75], drift: -0.35, offset: 0 },
  { from: [1.4, 0.65], drift: 0.4, offset: 0.35 },
  { from: [0.35, 0.2], drift: 0.12, offset: 0.62 },
  { from: [-0.95, 1.15], drift: -0.28, offset: 0.8 },
  { from: [1.0, 1.25], drift: 0.3, offset: 0.18 },
]

export function SweatDrops() {
  const ref = useRef(null)
  useTime((t) => {
    ref.current.children.forEach((drop, index) => {
      const { from, drift, offset } = SWEAT[index]
      const phase = (t * 0.7 + offset) % 1
      drop.position.set(from[0] + drift * phase, from[1] - 1.35 * phase * phase, 0.35 + 0.25 * phase)
      // Swell on appearing, shrink away at the end of the fall.
      drop.scale.setScalar(Math.min(phase * 6, 1, (1 - phase) * 4))
    })
  })
  return (
    <PopIn>
      <group ref={ref}>
        {SWEAT.map((drop) => (
          <group key={drop.offset}>
            <Droplet />
          </group>
        ))}
      </group>
    </PopIn>
  )
}

// The two painted tear streams: from the eye down to its puddle.
const STREAMS = [
  { x: -1.23, top: -0.02, bottom: -1.22, side: -1 },
  { x: -0.25, top: -0.24, bottom: -1.52, side: 1 },
]
const PER_STREAM = 8
const SPLASH = 0.82 // share of each cycle spent falling; the rest is the splash

export function Tears() {
  const ref = useRef(null)
  useTime((t) => {
    ref.current.children.forEach((tear, index) => {
      const stream = STREAMS[Math.floor(index / PER_STREAM)]
      const step = index % PER_STREAM
      const phase = (t * 0.8 + step / PER_STREAM) % 1
      const fall = Math.min(phase / SPLASH, 1)
      const splash = Math.max((phase - SPLASH) / (1 - SPLASH), 0)
      tear.position.set(
        stream.x + Math.sin(step * 2.3) * 0.05 + stream.side * splash * 0.35,
        MathUtils.lerp(stream.top, stream.bottom, fall * fall) + Math.sin(splash * Math.PI) * 0.14,
        0.22 + (step % 3) * 0.08 + splash * 0.2,
      )
      tear.rotation.set(t * 2 + step, t * 1.5 + step, 0)
      tear.scale.setScalar(Math.min(phase * 8, 1) * (1 - splash * 0.7))
    })
  })
  return (
    <group ref={ref}>
      {Array.from({ length: STREAMS.length * PER_STREAM }, (_, index) => (
        <Cube key={index} size={0.12} color={index % 3 ? COLORS.water : COLORS.waterLight} glow={COLORS.waterGlow} />
      ))}
    </group>
  )
}

function radialTexture(inner, outer) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = 128
  const context = canvas.getContext('2d')
  const gradient = context.createRadialGradient(64, 64, 0, 64, 64, 64)
  gradient.addColorStop(0, inner)
  gradient.addColorStop(1, outer)
  context.fillStyle = gradient
  context.fillRect(0, 0, 128, 128)
  return new CanvasTexture(canvas)
}

const GLOW = radialTexture('rgba(139, 92, 246, 0.75)', 'rgba(139, 92, 246, 0)')
const SHADOW = radialTexture('rgba(61, 20, 52, 0.4)', 'rgba(61, 20, 52, 0)')

/** Cool purple haze behind the crying pig. */
export function SadGlow() {
  const ref = useRef(null)
  useTime((t, delta) => {
    const target = 0.8 + Math.sin(t * 1.3) * 0.15
    ref.current.opacity = MathUtils.damp(ref.current.opacity, target, 4, delta)
  })
  return (
    <mesh position={[0, 0, -1.1]} renderOrder={-2}>
      <planeGeometry args={[5.6, 5]} />
      <meshBasicMaterial ref={ref} map={GLOW} transparent opacity={0} depthWrite={false} />
    </mesh>
  )
}

export function GroundShadow() {
  return (
    <mesh position={[0, -1.55, -0.4]} renderOrder={-1}>
      <planeGeometry args={[3.8, 0.7]} />
      <meshBasicMaterial map={SHADOW} transparent depthWrite={false} />
    </mesh>
  )
}
