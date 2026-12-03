import { Float, useTexture } from '@react-three/drei'
import { Canvas, useThree } from '@react-three/fiber'
import { Suspense, useEffect, useMemo, useRef } from 'react'
import { CanvasTexture, MathUtils, NearestFilter, SRGBColorSpace } from 'three'

import { ANCHORS, MOOD_NAMES, PX, spriteUrl, STAGE } from '../sprites'
import { REDUCED_MOTION, useTime } from '../useTime'
import { GroundShadow, SadGlow, Sparkles, SweatDrops, Tears } from './particles'

const SPRITE_URLS = MOOD_NAMES.map(spriteUrl)

/** Keep the pixel art razor-sharp. */
function sharpen(textures) {
  for (const texture of [textures].flat()) {
    texture.magFilter = NearestFilter
    texture.minFilter = NearestFilter
    texture.generateMipmaps = false
    texture.colorSpace = SRGBColorSpace
    texture.needsUpdate = true
  }
}

/** The sprite without its grey pixels (the cobweb), whose stacked copies would turn into a blot. */
function solidParts(image) {
  const canvas = document.createElement('canvas')
  canvas.width = image.width
  canvas.height = image.height
  const context = canvas.getContext('2d', { willReadFrequently: true })
  context.drawImage(image, 0, 0)
  const frame = context.getImageData(0, 0, canvas.width, canvas.height)
  const { data } = frame
  for (let i = 0; i < data.length; i += 4) {
    const low = Math.min(data[i], data[i + 1], data[i + 2])
    const high = Math.max(data[i], data[i + 1], data[i + 2])
    if (low > 80 && high - low < 30) data[i + 3] = 0
  }
  context.putImageData(frame, 0, 0)
  const texture = new CanvasTexture(canvas)
  sharpen(texture)
  return texture
}

// Darkened copies stacked behind the sprite give it a little thickness when it tilts.
const DEPTH_LAYERS = [-0.1, -0.075, -0.05, -0.025]
const SIDE_COLOR = '#5c2249'
const TINT = { happy: '#ffffff', worried: '#ffffff', crying: '#ece4ff' }

/** One mood image. All three stay mounted and cross-fade, so switching never flickers. */
function Sprite({ mood, texture, active }) {
  const group = useRef(null)
  const opacity = useRef(active ? 1 : 0)
  const { width, height } = texture.image
  const side = useMemo(() => solidParts(texture.image), [texture])
  useEffect(() => () => side.dispose(), [side])
  const [anchorX, anchorY] = ANCHORS[mood]
  // Offset the plane so the body centre of every mood sits on the same spot.
  const offset = [(width / 2 - anchorX) * PX, (anchorY - height / 2) * PX]

  useTime((_, delta) => {
    opacity.current = MathUtils.damp(opacity.current, active ? 1 : 0, 11, delta)
    group.current.visible = opacity.current > 0.02
    group.current.scale.setScalar(0.9 + 0.1 * opacity.current)
    for (const mesh of group.current.children) {
      mesh.material.opacity = opacity.current
      mesh.material.depthWrite = active
      mesh.renderOrder = active ? 2 : 1
    }
  })

  return (
    <group ref={group} visible={active}>
      {[...DEPTH_LAYERS, 0].map((z) => (
        <mesh key={z} position={[offset[0], offset[1], z]}>
          <planeGeometry args={[width * PX, height * PX]} />
          <meshBasicMaterial map={z ? side : texture} color={z ? SIDE_COLOR : TINT[mood]} transparent alphaTest={0.1} toneMapped={false} />
        </mesh>
      ))}
    </group>
  )
}

/** Body language of each mood: [x, y] offset and [tilt forward, lean sideways]. */
const MOTION = {
  happy: (t) => ({ x: 0, y: Math.abs(Math.sin(t * 2.8)) * 0.2, tilt: 0, lean: Math.sin(t * 1.4) * 0.025 }),
  worried: (t) => ({ x: Math.sin(t * 38) * 0.028, y: Math.sin(t * 2) * 0.03, tilt: 0.03, lean: Math.sin(t * 31) * 0.008 }),
  crying: (t) => ({ x: 0, y: -0.08 + Math.sin(t * 1.2) * 0.035, tilt: 0.2 + Math.sin(t * 0.9) * 0.04, lean: -0.05 + Math.sin(t * 0.7) * 0.025 }),
}

const FLOAT = {
  happy: { speed: 2.2, floatIntensity: 0.55, rotationIntensity: 0.22 },
  worried: { speed: 1.7, floatIntensity: 0.3, rotationIntensity: 0.14 },
  crying: { speed: 0.8, floatIntensity: 0.3, rotationIntensity: 0.1 },
}

const STILL = { speed: 0, floatIntensity: 0, rotationIntensity: 0 }

function Body({ mood }) {
  const ref = useRef(null)
  const textures = useTexture(SPRITE_URLS, sharpen)
  useTime((t, delta) => {
    const pose = MOTION[mood](t)
    ref.current.position.set(pose.x, pose.y, 0)
    ref.current.rotation.x = MathUtils.damp(ref.current.rotation.x, pose.tilt, 5, delta)
    ref.current.rotation.z = MathUtils.damp(ref.current.rotation.z, pose.lean, 8, delta)
  })
  return (
    <group ref={ref}>
      {MOOD_NAMES.map((name, index) => (
        <Sprite key={name} mood={name} texture={textures[index]} active={name === mood} />
      ))}
      {mood === 'worried' && <SweatDrops />}
      {mood === 'crying' && <Tears />}
    </group>
  )
}

/** Turns its children toward the cursor, wherever it is on the page. */
function CursorTilt({ children }) {
  const ref = useRef(null)
  const pointer = useRef({ x: 0, y: 0 })
  const canvas = useThree((state) => state.gl.domElement)

  useEffect(() => {
    if (REDUCED_MOTION) return undefined
    const follow = (event) => {
      const box = canvas.getBoundingClientRect()
      pointer.current = {
        x: MathUtils.clamp((event.clientX - box.left - box.width / 2) / (window.innerWidth / 2), -1, 1),
        y: MathUtils.clamp((event.clientY - box.top - box.height / 2) / (window.innerHeight / 2), -1, 1),
      }
    }
    const rest = () => {
      pointer.current = { x: 0, y: 0 }
    }
    window.addEventListener('pointermove', follow, { passive: true })
    document.documentElement.addEventListener('pointerleave', rest)
    return () => {
      window.removeEventListener('pointermove', follow)
      document.documentElement.removeEventListener('pointerleave', rest)
    }
  }, [canvas])

  useTime((_, delta) => {
    const { rotation } = ref.current
    rotation.y = MathUtils.damp(rotation.y, pointer.current.x * 0.55, 5, delta)
    rotation.x = MathUtils.damp(rotation.x, pointer.current.y * 0.3, 5, delta)
  })

  return <group ref={ref}>{children}</group>
}

const LIGHTS = {
  happy: { ambient: '#ffffff', key: '#fff2d6' },
  worried: { ambient: '#fff3ea', key: '#ffe9d0' },
  crying: { ambient: '#c4a6f0', key: '#a78bfa' },
}

function Scene({ mood }) {
  const viewport = useThree((state) => state.viewport)
  const fit = Math.min(viewport.width / STAGE.width, viewport.height / STAGE.height)
  const light = LIGHTS[mood]
  return (
    <>
      <ambientLight color={light.ambient} intensity={2.1} />
      <directionalLight color={light.key} intensity={1.4} position={[-3, 5, 6]} />
      {mood === 'crying' && <pointLight color="#7c5cf0" intensity={9} distance={8} position={[1.4, 0.4, 1.8]} />}
      <group scale={fit} position={[-STAGE.centerX * fit, -STAGE.centerY * fit, 0]}>
        {mood === 'crying' && <SadGlow />}
        <GroundShadow />
        <CursorTilt>
          <Float {...(REDUCED_MOTION ? STILL : FLOAT[mood])} floatingRange={[-0.12, 0.12]}>
            <Body mood={mood} />
            {mood === 'happy' && <Sparkles />}
          </Float>
        </CursorTilt>
      </group>
    </>
  )
}

const LABELS = {
  happy: 'Heo đất đang vui, đồng xu và tia sáng vàng bay quanh',
  worried: 'Heo đất đang lo lắng, toát mồ hôi',
  crying: 'Heo đất đang khóc',
}

export default function PiggyMascot3D({ mood = 'happy' }) {
  return (
    <div role="img" aria-label={LABELS[mood]} className="h-full w-full">
      <Canvas
        flat
        dpr={[1, 2]}
        camera={{ position: [0, 0, 10], fov: 32 }}
        fallback={<img src={spriteUrl(mood)} alt={LABELS[mood]} className="h-full w-full object-contain" />}
      >
        <Suspense fallback={null}>
          <Scene mood={mood} />
        </Suspense>
      </Canvas>
    </div>
  )
}
