// Reference data that several features read. Everything else lives in features/<name>/api.js.
import { useGet } from './useGet'

export const useMe = () => useGet('/auth/me')
export const useWallets = () => useGet('/wallets')
export const useCategories = () => useGet('/categories')
