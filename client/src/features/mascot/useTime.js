import { useFrame } from '@react-three/fiber'

export const REDUCED_MOTION =
  typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

/**
 * useFrame for the mascot. For people who asked for reduced motion, time stands still at `still`
 * and transitions finish at once.
 */
export function useTime(callback, still = 0) {
  useFrame(({ clock }, delta) => {
    if (REDUCED_MOTION) callback(still, 10)
    // A long pause (hidden tab) must not make damped values jump.
    else callback(clock.getElapsedTime(), Math.min(delta, 0.1))
  })
}
