import { AlertTriangle, Database } from 'lucide-react'
import type { ReactNode } from 'react'

export const SampleBadge = ({ text = 'Sample/demo data' }: { text?: string }) => (
  <span className="badge-sample"><Database size={11} /> {text}</span>
)
export const RiskBadge = ({ level }: { level: string }) => {
  const cls = level === 'HIGH' ? 'bg-red-100 text-red-800' : level === 'MODERATE'
    ? 'bg-amber-100 text-amber-800' : level === 'LOW' ? 'bg-emerald-100 text-emerald-800' : 'bg-gray-100 text-gray-600'
  return <span className={`inline-flex items-center gap-1 text-xs font-bold px-2.5 py-1 rounded-full ${cls}`}>
    {(level === 'HIGH' || level === 'MODERATE') && <AlertTriangle size={12} />}{level}</span>
}
export const Stat = ({ label, value, sub }: { label: string; value: ReactNode; sub?: string }) => (
  <div className="card"><p className="text-sm text-muted">{label}</p>
    <p className="text-2xl font-bold mt-1">{value}</p>{sub && <p className="text-xs text-muted mt-1">{sub}</p>}</div>
)
export const Loading = () => <div className="p-10 text-center text-muted animate-pulse">Loading…</div>
export const ErrorBox = ({ msg }: { msg: string }) => (
  <div className="card border-red-200 bg-red-50 text-red-800"><b>Something went wrong:</b> {msg}
    <p className="text-sm mt-1">Is the backend running on http://localhost:8000?</p></div>
)
export const Empty = ({ msg }: { msg: string }) => <div className="card text-center text-muted py-10">{msg}</div>
export const inr = (n?: number | null) => n == null ? '—' : `₹${Math.round(n).toLocaleString('en-IN')}`
