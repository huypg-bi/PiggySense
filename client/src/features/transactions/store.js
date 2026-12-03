import { create } from 'zustand'

/** The transaction dialog is global: `editing` holds a transaction, or null for a new one. */
export const useUiStore = create((set) => ({
  dialog: null,
  openNew: (tab = 'manual') => set({ dialog: { editing: null, tab } }),
  openEdit: (transaction) => set({ dialog: { editing: transaction, tab: 'manual' } }),
  closeDialog: () => set({ dialog: null }),
}))
