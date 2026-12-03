// Sprites cut from src/assets/piggy-ref.png (white background removed).
import crying from '@/assets/piggy-crying.png'
import happy from '@/assets/piggy-happy.png'
import worried from '@/assets/piggy-worried.png'

export const MOOD_NAMES = ['happy', 'worried', 'crying']

const URLS = { happy, worried, crying }

export const spriteUrl = (mood) => URLS[mood]

/** Scene units per sprite pixel. Every mood uses the same scale, so the pig never changes size. */
export const PX = 0.01

/**
 * The centre of the pig's body inside each image, in pixels from its top-left corner. Aligning on
 * it keeps the pig in place when the mood changes, although the crops differ (coin, "!", cobweb).
 * Re-measure these if the images are cut again.
 */
export const ANCHORS = { happy: [171, 278], worried: [169, 238], crying: [166, 157] }

/** Room needed to fit any mood, in scene units, and the middle of that box from the anchor. */
export const STAGE = { width: 4.4, height: 4.8, centerX: 0.12, centerY: 0.56 }
