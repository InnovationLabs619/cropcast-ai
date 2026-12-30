const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'
export const getToken = () => localStorage.getItem('cropcast_token')
export const setToken = (t: string | null) => t ? localStorage.setItem('cropcast_token', t) : localStorage.removeItem('cropcast_token')

export async function api<T = any>(path: string, opts: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...opts,
    headers: { 'Content-Type': 'application/json', ...(getToken() ? { Authorization: `Bearer ${getToken()}` } : {}), ...(opts.headers || {}) },
  })
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try { msg = (await res.json()).detail || msg } catch { /* keep default */ }
    throw new Error(msg)
  }
  return res.json()
}
export async function apiForm<T = any>(path: string, form: FormData): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { method: 'POST', body: form,
    headers: getToken() ? { Authorization: `Bearer ${getToken()}` } : {} })
  if (!res.ok) throw new Error(`Upload failed (${res.status})`)
  return res.json()
}
export async function downloadCsv(path: string, filename: string) {
  const res = await fetch(`${BASE}${path}`, { headers: getToken() ? { Authorization: `Bearer ${getToken()}` } : {} })
  if (!res.ok) throw new Error(`Export failed (${res.status})`)
  const blob = await res.blob()
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = filename; a.click()
  URL.revokeObjectURL(a.href)
}
export type User = { id: number; full_name: string; email: string; role: string; state?: string;
  district?: string; village?: string; preferred_language?: string; verification_status?: string }
