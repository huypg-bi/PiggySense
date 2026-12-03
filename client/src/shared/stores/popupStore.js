import { create } from 'zustand'

// The one popup in the middle of the screen. `popup` outlives `open` so it can animate out.
export const usePopupStore = create((set, get) => ({
  open: false,
  popup: null,
  show: (popup) =>
    new Promise((resolve) => {
      get().answer(false) // a newer popup replaces an unanswered one
      set({ open: true, popup: { returnFocus: document.activeElement, ...popup, resolve } })
    }),
  answer: (value) => {
    if (!get().open) return
    set({ open: false })
    get().popup.resolve(value)
  },
}))

/** Asks a yes/no question; resolves to true only when the user agrees. */
export const confirmPopup = ({ level = 'warning', confirmLabel = 'Đồng ý', cancelLabel = 'Hủy', ...rest }) =>
  usePopupStore.getState().show({ level, confirmLabel, cancelLabel, ...rest })

/** Tells the user something and waits until they close it. */
export const alertPopup = ({ level = 'warning', confirmLabel = 'Đã hiểu', ...rest }) =>
  usePopupStore.getState().show({ level, confirmLabel, cancelLabel: null, ...rest })
