import { useEffect, useState } from 'react'
import { Sprout, ArrowLeft } from 'lucide-react'
import { api, setToken, type User } from '../services/api'
import { ErrorBox } from '../components/ui'

export default function Auth({ mode, onDone, onBack, switchMode }:
  { mode: 'login' | 'register'; onDone: (u: User) => void; onBack: () => void; switchMode: () => void }) {
  const [form, setForm] = useState<any>({ role: 'farmer', preferred_language: 'en', state: 'Telangana' })
  const [ref, setRef] = useState<any>(null)
  const [err, setErr] = useState(''); const [busy, setBusy] = useState(false)
  useEffect(() => { api('/api/reference').then(setRef).catch(() => {}) }, [])
  const districts = ref?.states?.find((s: any) => s.name === form.state)?.districts || []
  const set = (k: string, v: string) => setForm({ ...form, [k]: v })
  async function submit(e: any) {
    e.preventDefault(); setBusy(true); setErr('')
    try {
      const r = mode === 'login'
        ? await api('/api/auth/login', { method: 'POST', body: JSON.stringify({ email: form.email, password: form.password }) })
        : await api('/api/auth/register', { method: 'POST', body: JSON.stringify(form) })
      setToken(r.token); onDone(r.user)
    } catch (e: any) { setErr(e.message) } finally { setBusy(false) }
  }
  async function demo(email: string, password: string) {
    setBusy(true); setErr('')
    try { const r = await api('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }); setToken(r.token); onDone(r.user) }
    catch (e: any) { setErr(e.message) } finally { setBusy(false) }
  }
  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md">
        <button onClick={onBack} className="flex items-center gap-1 text-primary font-medium mb-4"><ArrowLeft size={16} /> Back</button>
        <div className="card">
          <h1 className="text-2xl font-extrabold flex items-center gap-2 text-primary"><Sprout /> {mode === 'login' ? 'Login' : 'Create account'}</h1>
          {err && <div className="mt-4"><ErrorBox msg={err} /></div>}
          <form onSubmit={submit} className="mt-5 space-y-4">
            {mode === 'register' && <>
              <div><label className="label">Full name</label><input className="input" required onChange={e => set('full_name', e.target.value)} /></div>
              <div><label className="label">I am a</label>
                <select className="input" value={form.role} onChange={e => set('role', e.target.value)}>
                  <option value="farmer">Farmer</option><option value="officer">Agricultural Officer (needs admin approval)</option>
                </select></div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="label">Phone</label><input className="input" onChange={e => set('phone', e.target.value)} /></div>
                <div><label className="label">Language</label>
                  <select className="input" onChange={e => set('preferred_language', e.target.value)}>
                    <option value="en">English</option><option value="te">తెలుగు</option></select></div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="label">State</label>
                  <select className="input" value={form.state} onChange={e => set('state', e.target.value)}>
                    <option>Telangana</option><option>Andhra Pradesh</option></select></div>
                <div><label className="label">District</label>
                  <select className="input" onChange={e => set('district', e.target.value)}>
                    <option value="">Select…</option>{districts.map((d: any) => <option key={d.id}>{d.name}</option>)}</select></div>
              </div>
              {form.role === 'farmer'
                ? <div><label className="label">Village</label><input className="input" onChange={e => set('village', e.target.value)} /></div>
                : <div><label className="label">Designation</label><input className="input" placeholder="e.g. Mandal Agricultural Officer" onChange={e => set('designation', e.target.value)} /></div>}
            </>}
            <div><label className="label">Email</label><input className="input" type="email" required onChange={e => set('email', e.target.value)} /></div>
            <div><label className="label">Password</label><input className="input" type="password" required minLength={6} onChange={e => set('password', e.target.value)} /></div>
            <button className="btn w-full justify-center" disabled={busy}>{busy ? 'Please wait…' : mode === 'login' ? 'Login' : 'Register'}</button>
          </form>
          <button className="text-primary font-medium text-sm mt-4" onClick={switchMode}>
            {mode === 'login' ? 'New here? Create an account' : 'Already registered? Login'}</button>
          <div className="border-t mt-5 pt-4">
            <p className="text-xs font-bold uppercase text-muted mb-2">Demo accounts (sample data)</p>
            <div className="grid grid-cols-3 gap-2">
              <button className="btn-ghost justify-center !px-2 text-sm" disabled={busy} onClick={() => demo('farmer@cropcast.demo', 'farmer123')}>Farmer</button>
              <button className="btn-ghost justify-center !px-2 text-sm" disabled={busy} onClick={() => demo('officer@cropcast.demo', 'officer123')}>Officer</button>
              <button className="btn-ghost justify-center !px-2 text-sm" disabled={busy} onClick={() => demo('admin@cropcast.demo', 'admin123')}>Admin</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
