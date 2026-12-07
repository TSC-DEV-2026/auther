import { create } from "zustand"

export type ToastKind = "success" | "error" | "warning"

export type Toast = {
  id: number
  kind: ToastKind
  message: string
}

type ToastState = {
  toasts: Toast[]
  push: (kind: ToastKind, message: string) => void
  dismiss: (id: number) => void
}

let counter = 0

export const useToastStore = create<ToastState>((set) => ({
  toasts: [],
  push: (kind, message) => {
    counter += 1
    const id = counter
    set((state) => ({ toasts: [...state.toasts.slice(-3), { id, kind, message }] }))
    window.setTimeout(() => {
      set((state) => ({ toasts: state.toasts.filter((toast) => toast.id !== id) }))
    }, 4500)
  },
  dismiss: (id) => set((state) => ({ toasts: state.toasts.filter((toast) => toast.id !== id) })),
}))

export function toastSuccess(message: string) {
  useToastStore.getState().push("success", message)
}

export function toastError(message: string) {
  useToastStore.getState().push("error", message)
}

export function toastWarning(message: string) {
  useToastStore.getState().push("warning", message)
}
