import { useQuery } from '@tanstack/react-query'

import { http } from './http'

export const useGet = (path, params, options) =>
  useQuery({
    queryKey: [path, params ?? null],
    queryFn: async () => (await http.get(path, { params })).data,
    ...options,
  })
