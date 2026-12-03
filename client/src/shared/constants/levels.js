// One colour language for every notification: green = fine, orange = heads-up, red = urgent.
export const LEVEL_STYLES = {
  ok: {
    text: 'text-green-700',
    box: 'border-green-200 bg-green-50 text-green-800',
    chip: 'bg-green-100 text-green-800',
    bar: 'bg-green-600',
  },
  warning: {
    text: 'text-orange-700',
    box: 'border-orange-200 bg-orange-50 text-orange-800',
    chip: 'bg-orange-100 text-orange-800',
    bar: 'bg-orange-500',
  },
  urgent: {
    text: 'text-red-700',
    box: 'border-red-200 bg-red-50 text-red-800',
    chip: 'bg-red-100 text-red-800',
    bar: 'bg-red-600',
  },
}

export const MOOD_LEVELS = { happy: 'ok', worried: 'warning', crying: 'urgent' }
