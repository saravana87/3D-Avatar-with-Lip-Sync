import { Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { OrbitControls, useGLTF } from '@react-three/drei'
import { Box3, Vector3 } from 'three'
import './App.css'

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'
const MODEL_PATH = '/avatar.glb'

const BLENDSHAPE_NAMES = [
  'jawOpen',
  'mouthClose',
  'mouthSmile_L',
  'mouthSmile_R',
  'mouthFunnel',
  'mouthPucker',
  'mouthWide',
  'mouthUpperUp_L',
  'mouthUpperUp_R',
  'mouthLowerDown_L',
  'mouthLowerDown_R',
  'mouthDimple_L',
  'mouthDimple_R',
  'tongueOut'
]

function App() {
  const [text, setText] = useState('Hi there! Welcome to our avatar demo.')
  const [emotion, setEmotion] = useState('friendly')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [playback, setPlayback] = useState(null)
  const [assetAvailable, setAssetAvailable] = useState(false)
  const audioContextRef = useRef(null)

  useEffect(() => {
    let isMounted = true
    fetch(`${MODEL_PATH}?t=${Date.now()}`, {
      method: 'HEAD',
      cache: 'no-store'
    })
      .then((response) => {
        if (!isMounted) return
        const contentType = response.headers.get('content-type') ?? ''
        const looksLikeGlb = /gltf|octet-stream/i.test(contentType)
        setAssetAvailable(response.ok && looksLikeGlb)
      })
      .catch(() => {
        if (!isMounted) return
  setAssetAvailable(false)
      })
    return () => {
      isMounted = false
    }
  }, [])

  const handleSpeak = async () => {
    if (!text.trim()) {
      setError('Enter some text to synthesize.')
      return
    }

    setError('')
    setIsLoading(true)

    try {
      if (!audioContextRef.current) {
        audioContextRef.current = createAudioContext()
      }
      await audioContextRef.current.resume()

      const response = await fetch(`${API_BASE}/api/synthesize`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ text, emotion: emotion || null })
      })

      if (!response.ok) {
        throw new Error('Synthesis failed. Check backend logs for details.')
      }

      const data = await response.json()
      const audioBuffer = await decodeBase64Audio(
        data.audio_base64,
        audioContextRef.current
      )

      const source = audioContextRef.current.createBufferSource()
      source.buffer = audioBuffer
      source.connect(audioContextRef.current.destination)
      const startTime = audioContextRef.current.currentTime + 0.05
      source.start(startTime)

      setPlayback({
        keyframes: data.keyframes,
        duration: data.duration,
        audioContext: audioContextRef.current,
        startTime
      })
    } catch (fetchError) {
      console.error(fetchError)
      setError(fetchError.message)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="app">
      <section className="sidebar">
        <h1>3D Avatar Lip-Sync POC</h1>
        <label className="field">
          <span>Utterance</span>
          <textarea
            value={text}
            onChange={(event) => setText(event.target.value)}
            rows={6}
            placeholder="Type something for the avatar to say"
          />
        </label>
        <label className="field">
          <span>Emotion hint (optional)</span>
          <input
            type="text"
            value={emotion}
            onChange={(event) => setEmotion(event.target.value)}
            placeholder="friendly, cheerful, customerservice..."
          />
        </label>
        <button className="primary" onClick={handleSpeak} disabled={isLoading}>
          {isLoading ? 'Synthesizing…' : 'Speak'}
        </button>
        {error && <p className="error">{error}</p>}
        {!assetAvailable && (
          <p className="hint">
            Place a rigged avatar at <code>public/avatar.glb</code> to replace the
            fallback mesh.
          </p>
        )}
        <div className="notes">
          <strong>Tips</strong>
          <ul>
            <li>Animations update in real-time from backend keyframes.</li>
            <li>Use Chrome/Edge for best WebGL performance.</li>
            <li>Inspect the console for viseme timing logs while debugging.</li>
          </ul>
        </div>
      </section>
      <main className="stage">
        <Canvas camera={{ position: [0, 1.4, 2.8], fov: 35 }} shadows>
          <color attach="background" args={[0x111321]} />
          <hemisphereLight intensity={0.35} groundColor={0x202020} />
          <directionalLight
            castShadow
            position={[2, 4, 3]}
            intensity={1.15}
            shadow-mapSize-width={1024}
            shadow-mapSize-height={1024}
          />
          <Suspense fallback={null}>
            {assetAvailable ? (
              <RiggedAvatar playback={playback} />
            ) : (
              <FallbackAvatar playback={playback} />
            )}
          </Suspense>
          <mesh
            rotation={[-Math.PI / 2, 0, 0]}
            position={[0, 0, 0]}
            receiveShadow
          >
            <planeGeometry args={[10, 10]} />
            <shadowMaterial opacity={0.18} />
          </mesh>
          <OrbitControls
            enablePan={false}
            minDistance={1}
            maxDistance={4}
            target={[0, 1.4, 0]}
          />
        </Canvas>
      </main>
    </div>
  )
}

function RiggedAvatar({ playback }) {
  const gltf = useGLTF(MODEL_PATH)

  const morphMeshes = useMemo(() => {
    const meshes = []
    gltf.scene.traverse((child) => {
      if (child.isSkinnedMesh && child.morphTargetInfluences) {
        meshes.push(child)
      }
      if (child.isMesh || child.isSkinnedMesh) {
        child.castShadow = true
        child.receiveShadow = true
      }
    })
    return meshes
  }, [gltf.scene])

  useMemo(() => {
    const box = new Box3().setFromObject(gltf.scene)
    const center = new Vector3()
    box.getCenter(center)
    gltf.scene.position.sub(center)
    gltf.scene.position.y += 1.4
  }, [gltf.scene])

  useBlendshapePlayback({ meshes: morphMeshes, playback })

  return <primitive object={gltf.scene} />
}

function FallbackAvatar({ playback }) {
  const upperMouth = useRef()
  const lowerMouth = useRef()

  useFrame(() => {
    const weights = computeCurrentWeights(playback, ['jawOpen', 'mouthSmile_L'])
    const open = weights.jawOpen ?? 0
    const smile = weights.mouthSmile_L ?? 0
    if (upperMouth.current && lowerMouth.current) {
      upperMouth.current.position.y = 0.15 + smile * 0.1
      lowerMouth.current.position.y = -0.15 - open * 0.3
      lowerMouth.current.scale.y = 1 + open * 0.8
    }
  })

  return (
    <group position={[0, 1.4, 0]}>
      <mesh castShadow>
        <sphereGeometry args={[0.5, 32, 32]} />
        <meshStandardMaterial color="#ffe0bd" />
      </mesh>
      <group position={[0, -0.1, 0.45]}>
        <mesh ref={upperMouth} rotation={[0, 0, Math.PI / 2]}>
          <capsuleGeometry args={[0.05, 0.15, 4, 8]} />
          <meshStandardMaterial color="#d4545d" />
        </mesh>
        <mesh ref={lowerMouth} position={[0, -0.08, 0]} rotation={[0, 0, Math.PI / 2]}>
          <capsuleGeometry args={[0.06, 0.18, 4, 8]} />
          <meshStandardMaterial color="#c41e3a" />
        </mesh>
      </group>
      <mesh position={[-0.2, 0.2, 0.48]} castShadow>
        <sphereGeometry args={[0.07, 16, 16]} />
        <meshStandardMaterial color="#000" />
      </mesh>
      <mesh position={[0.2, 0.2, 0.48]} castShadow>
        <sphereGeometry args={[0.07, 16, 16]} />
        <meshStandardMaterial color="#000" />
      </mesh>
    </group>
  )
}

function useBlendshapePlayback({ meshes, playback }) {
  const dictionaryRef = useRef([])

  useEffect(() => {
    dictionaryRef.current = meshes.map((mesh) => ({
      dictionary: mesh.morphTargetDictionary,
      influences: mesh.morphTargetInfluences
    }))
  }, [meshes])

  useFrame(() => {
    if (!playback) {
      resetInfluences(dictionaryRef.current)
      return
    }

    const weights = computeCurrentWeights(playback, BLENDSHAPE_NAMES)
    for (const target of dictionaryRef.current) {
      if (!target.dictionary) continue
      for (const name of BLENDSHAPE_NAMES) {
        const index = target.dictionary[name]
        if (index === undefined) continue
        target.influences[index] = weights[name] ?? 0
      }
    }
  })
}

function computeCurrentWeights(playback, names) {
  if (!playback || !playback.audioContext) {
    return zeroWeights(names)
  }

  const { keyframes, startTime, duration, audioContext } = playback
  const elapsed = audioContext.currentTime - startTime

  if (!keyframes?.length || elapsed < 0 || elapsed > duration + 0.05) {
    return zeroWeights(names)
  }

  let previous = keyframes[0]
  let next = keyframes[keyframes.length - 1]

  for (let index = 0; index < keyframes.length - 1; index += 1) {
    const current = keyframes[index]
    const upcoming = keyframes[index + 1]
    if (elapsed >= current.time && elapsed <= upcoming.time) {
      previous = current
      next = upcoming
      break
    }
  }

  const span = Math.max(next.time - previous.time, 1e-3)
  const alpha = Math.min(Math.max((elapsed - previous.time) / span, 0), 1)

  const weights = {}
  for (const name of names) {
    const start = previous.weights?.[name] ?? 0
    const end = next.weights?.[name] ?? 0
    weights[name] = start + (end - start) * alpha
  }

  return weights
}

function resetInfluences(targets) {
  for (const target of targets) {
    if (!target.dictionary) continue
    for (const name of Object.keys(target.dictionary)) {
      const index = target.dictionary[name]
      target.influences[index] = 0
    }
  }
}

function zeroWeights(names) {
  return names.reduce((accumulator, name) => {
    accumulator[name] = 0
    return accumulator
  }, {})
}

async function decodeBase64Audio(base64String, audioContext) {
  const binary = atob(base64String)
  const buffer = new ArrayBuffer(binary.length)
  const view = new Uint8Array(buffer)
  for (let index = 0; index < binary.length; index += 1) {
    view[index] = binary.charCodeAt(index)
  }
  return audioContext.decodeAudioData(buffer)
}

function createAudioContext() {
  const Context = window.AudioContext || window.webkitAudioContext
  if (!Context) {
    throw new Error('This browser does not support the Web Audio API.')
  }
  return new Context()
}

export default App
