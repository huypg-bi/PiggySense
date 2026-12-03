import { Eye } from 'lucide-react'
import { Component, lazy, Suspense, useState } from 'react'

import { Loading } from '@/shared/components/feedback'
import { LEVEL_STYLES, MOOD_LEVELS } from '@/shared/constants/levels'
import { cn } from '@/utils/cn'

import { spriteUrl } from '../sprites'

// three.js is large, so it loads after the numbers are on screen.
const PiggyMascot3D = lazy(() => import('./PiggyMascot3D'))

class MascotBoundary extends Component {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    if (!this.state.failed) return this.props.children
    return <img src={spriteUrl(this.props.mood)} alt="Heo đất PiggySense" className="h-full w-full object-contain" />
  }
}

const MOODS = {
  happy: { label: 'Vui vẻ', title: 'Heo đang vui!', backdrop: 'from-amber-50 to-pink-100' },
  worried: { label: 'Lo lắng', title: 'Heo hơi lo rồi đó…', backdrop: 'from-orange-50 to-amber-100' },
  crying: { label: 'Khóc', title: 'Heo khóc mất rồi!', backdrop: 'from-purple-200 to-rose-200' },
}

/** The piggy in its mood, with buttons to preview the other moods. */
export default function MascotStage({ mood: actualMood }) {
  const [preview, setPreview] = useState(null)
  const mood = preview ?? actualMood
  const info = MOODS[mood]

  return (
    <div className={cn('relative flex min-h-96 min-w-0 flex-col bg-gradient-to-b transition-colors duration-500', info.backdrop)}>
      <span className={cn('absolute top-3 left-3 z-10 rounded-full px-3 py-1 text-xs font-semibold', LEVEL_STYLES[MOOD_LEVELS[mood]].chip)}>
        {info.title}
      </span>
      <div className="h-72 flex-1">
        <MascotBoundary mood={mood}>
          <Suspense fallback={<Loading label="Đang gọi heo ra…" />}>
            <PiggyMascot3D mood={mood} />
          </Suspense>
        </MascotBoundary>
      </div>
      <div role="group" aria-label="Xem thử tâm trạng heo" className="flex flex-wrap items-center justify-center gap-1 p-3 text-xs">
        <Eye className="size-3.5 text-muted-foreground" aria-hidden="true" />
        <span className="mr-1 text-muted-foreground">Xem thử:</span>
        {[[null, 'Theo dữ liệu'], ...Object.entries(MOODS).map(([key, value]) => [key, value.label])].map(
          ([key, label]) => (
            <button
              key={label}
              type="button"
              aria-pressed={preview === key}
              onClick={() => setPreview(key)}
              className={cn(
                'rounded-full border bg-white/70 px-2.5 py-1 font-medium',
                preview === key && 'border-primary bg-primary text-primary-foreground',
              )}
            >
              {label}
            </button>
          ),
        )}
      </div>
    </div>
  )
}
