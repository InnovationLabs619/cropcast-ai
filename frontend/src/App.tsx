import { useEffect, useState } from 'react'
import { Sprout, LogOut, Languages } from 'lucide-react'
import Landing from './pages/public/Landing'
import Auth from './pages/Auth'
import FarmerApp from './pages/farmer/FarmerApp'
import OfficerApp from './pages/officer/OfficerApp'
import AdminApp from './pages/admin/AdminApp'
import { api, getToken, setToken, type User } from './services/api'
import type { Lang } from './localization/strings'

export default function App() {
  const [view, setView] = useState<'landing' | 'login' | 'register' | 'app'>('landing')
  const [user, setUser] = useState<User | null>(null)
  const [lang, setLang] = useState<Lang>('en')
  useEffect(() => {
    if (getToken()) api('/api/auth/profile').then(u => { setUser(u); setView('app'); if (u.preferred_language === 'te') setLang('te') }).catch(() => setToken(null))
  }, [])
  function logout() { setToken(null); setUser(null); setView('landing') }
  if (view === 'landing') return <Landing onGetStarted={() => setView('register')} onLogin={() => setView('login')} />
  if (view === 'login' || view === 'register')
    return <Auth mode={view} onBack={() => setView('landing')}
      switchMode={() => setView(view === 'login' ? 'register' : 'login')}
      onDone={u => { setUser(u); setView('app'); if (u.preferred_language === 'te') setLang('te') }} />
  if (!user) return null
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-emerald-900/10 no-print">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 font-extrabold text-primary"><Sprout /> CROPCAST AI
            <span className="text-xs font-bold bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full uppercase">{user.role}</span>
            {user.verification_status === 'pending' && <span className="text-xs font-bold bg-amber-100 text-amber-800 px-2 py-0.5 rounded-full">pending approval</span>}
          </div>
          <div className="flex items-center gap-2">
            <button className="btn-ghost !px-3 !py-2 text-sm" onClick={() => setLang(lang === 'en' ? 'te' : 'en')}>
              <Languages size={16} /> {lang === 'en' ? 'తెలుగు' : 'English'}</button>
            <span className="hidden sm:block text-sm text-muted">{user.full_name}</span>
            <button className="btn-ghost !px-3 !py-2 text-sm" onClick={logout}><LogOut size={16} /> Logout</button>
          </div>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-4 py-6">
        {user.role === 'officer' && user.verification_status !== 'approved' ? (
          <div className="card text-center py-14">
            <h2 className="text-xl font-extrabold">Officer account pending approval</h2>
            <p className="text-muted mt-2">An admin must approve your officer account before district analytics unlock.
              Demo: login as admin and approve it under Users & Officers.</p></div>
        ) : user.role === 'farmer' ? <FarmerApp user={user} lang={lang} />
          : user.role === 'officer' ? <OfficerApp lang={lang} /> : <AdminApp />}
      </main>
      <footer className="text-center text-xs text-muted py-6">CROPCAST AI · Sample/demo data labelled throughout · Forecasts are decision support, not guarantees</footer>
    </div>
  )
}
