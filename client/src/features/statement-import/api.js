import { http } from '@/shared/api/http'

import { toPayload } from './rows'

export async function previewStatement(file, walletId) {
  const body = new FormData()
  body.append('file', file)
  body.append('wallet_id', walletId)
  return (await http.post('/transactions/import-csv', body, { timeout: 60000 })).data
}

export async function commitStatement(filename, rows) {
  const payload = { filename, rows: rows.map(toPayload) }
  return (await http.post('/transactions/import-csv/commit', payload, { timeout: 60000 })).data
}
