import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { Sprout, TrendingDown, MapPin, Bell, BarChart3, Users, ShieldCheck, ChevronDown, ArrowRight, CloudRain, Store } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend } from 'recharts'
import { api } from '../../services/api'
import { SampleBadge, RiskBadge, inr } from '../../components/ui'

export default function Landing({ onGetStarted, onLogin }: { onGetStarted: () => void; onLogin: () => void }) {
  const [risk, setRisk] = useState<any>(null)
  const [compare, setCompare] = useState<any[]>([])
  const [forecast, setForecast] = useState<any>(null)
  const [openFaq, setOpenFaq] = useState(-1)
  useEffect(() => {
    api('/api/risk/overview').then(setRisk).catch(() => {})
    api('/api/markets/compare').then(setCompare).catch(() => {})
    api('/api/forecasts/prices?market_id=8&horizon=30').then(setForecast).catch(() => {})
  }, [])
  const chartData = forecast ? [
    ...forecast.history.slice(-45).map((h: any) => ({ date: h.date.slice(5), actual: h.modal_price })),
    ...forecast.points.map((p: any) => ({ date: p.date.slice(5), predicted: p.predicted, lower: p.lower, upper: p.upper })),
  ] : []
  const faqs = [
    ['Which crops and regions are supported?', 'Tomato in Telangana and Andhra Pradesh first (12 districts, 12 mandis in the current build). The design is crop/state-agnostic so more can be added without a rewrite.'],
    ['Is the data real?', 'Not yet. No AGMARKNET/DES/IMD credentials were available for this build, so it runs on a clearly labelled SAMPLE_DEMO dataset. Admins can import real AGMARKNET/DES/IMD CSV exports today; every screen and API response labels sample vs actual vs predicted values.'],
    ['How is glut risk calculated?', 'Supply Index = forecast arrivals ÷ historical seasonal median arrivals × 100. MODERATE when forecast arrivals pass the seasonal 75th percentile; HIGH only when they pass the 90th percentile AND the price forecast is falling. It is a deterministic, explainable rule — not a probability.'],
    ['Does it guarantee prices?', 'No. Forecasts show an uncertainty range, model version and data coverage, and are decision support only. Always compare nearby mandis and consult your agricultural officer.'],
    ['Is Telugu supported?', 'Yes — farmer-facing navigation, alerts and notifications support English and Telugu.'],
  ]
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 bg-bg/90 backdrop-blur border-b border-emerald-900/10">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-2 font-extrabold text-lg text-primary"><Sprout /> CROPCAST AI</div>
          <nav className="hidden md:flex gap-6 text-sm font-medium">
            <a href="#problem">Problem</a><a href="#how">How it works</a><a href="#intelligence">Intelligence</a><a href="#faq">FAQ</a>
          </nav>
          <div className="flex gap-2"><button className="btn-ghost !px-4 !py-2" onClick={onLogin}>Login</button>
            <button className="btn !px-4 !py-2" onClick={onGetStarted}>Get Started</button></div>
        </div>
      </header>

      <section className="bg-gradient-to-br from-primary via-secondary to-emerald-700 text-white">
        <div className="max-w-7xl mx-auto px-4 py-16 md:py-24 grid md:grid-cols-2 gap-10 items-center">
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
            <p className="uppercase tracking-widest text-accent font-bold text-sm">Predict the crop glut before the harvest</p>
            <h1 className="text-4xl md:text-6xl font-extrabold leading-tight mt-3">Know the harvest before the market does.</h1>
            <p className="mt-4 text-emerald-50/90 text-lg">AI-powered agricultural intelligence that helps farmers and agricultural officers anticipate crop supply surges and potential market price risks.</p>
            <div className="flex flex-wrap gap-3 mt-8">
              <button className="btn !bg-accent !text-ink" onClick={onGetStarted}>Get Started <ArrowRight size={18} /></button>
              <a href="#intelligence" className="btn-ghost !bg-transparent !text-white !border-white/40">Explore Agricultural Intelligence</a>
            </div>
            <p className="mt-4 text-sm text-emerald-100/80">Tomato · Telangana & Andhra Pradesh · English / తెలుగు</p>
          </motion.div>
          <div className="card !bg-white/95 text-ink">
            <div className="flex items-center justify-between"><h3 className="font-bold">Madanapalle tomato price — history & 30-day forecast</h3><SampleBadge /></div>
            {chartData.length ? (
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={chartData}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} unit="₹" /><Tooltip /><Legend />
                  <Line type="monotone" dataKey="actual" stroke="#166534" dot={false} name="Actual (sample)" />
                  <Line type="monotone" dataKey="predicted" stroke="#dc2626" strokeDasharray="6 4" dot={false} name="Predicted" />
                  <Line type="monotone" dataKey="upper" stroke="#fca5a5" dot={false} name="Upper range" />
                  <Line type="monotone" dataKey="lower" stroke="#fca5a5" dot={false} name="Lower range" />
                </LineChart></ResponsiveContainer>
            ) : <p className="text-muted py-16 text-center">Start the backend to see live sample-data charts.</p>}
            <p className="text-xs text-muted">Forecast ≠ guaranteed price. Model: {forecast?.model_version || '—'} · {forecast?.interval_type || ''}</p>
          </div>
        </div>
      </section>

      <section id="problem" className="max-w-7xl mx-auto px-4 py-16">
        <h2 className="text-3xl font-extrabold">The crop glut problem</h2>
        <p className="text-muted mt-3 max-w-3xl">When many farmers sow tomato at the same time, harvests arrive together, mandis flood, and prices can crash below cost — with no warning. CROPCAST AI estimates sowing trends early and warns of potential price-crash risk before the harvest, not after it.</p>
        <div className="grid md:grid-cols-3 gap-5 mt-8">
          {[['Same sowing, same harvest', 'Uncoordinated sowing concentrates harvest into a few weeks.', Sprout],
            ['Arrivals spike, prices fall', 'Mandi arrivals surge exactly when every farmer must sell a perishable crop.', TrendingDown],
            ['No early signal', 'Farmers learn about oversupply at the mandi gate. Officers see it after the crash.', Bell]].map(([t, d, Icon]: any) => (
            <div key={t} className="card"><Icon className="text-secondary" /><h3 className="font-bold mt-3">{t}</h3><p className="text-muted text-sm mt-1">{d}</p></div>))}
        </div>
      </section>

      <section id="how" className="bg-white border-y border-emerald-900/10">
        <div className="max-w-7xl mx-auto px-4 py-16">
          <h2 className="text-3xl font-extrabold">How CROPCAST AI works</h2>
          <div className="grid md:grid-cols-4 gap-5 mt-8">
            {[['1. Collect signals', 'Farmer sowing registrations, mandi prices & arrivals, production history, weather.', DatabaseIcon],
              ['2. Forecast supply & price', 'Production, arrival and price models with chronological validation and baselines.', BarChart3],
              ['3. Detect glut risk', 'Supply Index vs seasonal percentiles; HIGH only with falling price forecasts.', ShieldCheck],
              ['4. Alert early', 'Explainable alerts in English/Telugu for farmers; district analytics for officers.', Bell]].map(([t, d, Icon]: any) => (
              <div key={t} className="card !shadow-none bg-bg"><Icon className="text-secondary" /><h3 className="font-bold mt-3">{t}</h3><p className="text-muted text-sm mt-1">{d}</p></div>))}
          </div>
        </div>
      </section>

      <section id="intelligence" className="max-w-7xl mx-auto px-4 py-16">
        <div className="flex items-center gap-3 flex-wrap"><h2 className="text-3xl font-extrabold">Regional intelligence, live from the API</h2><SampleBadge /></div>
        {risk ? (
          <div className="grid md:grid-cols-3 gap-5 mt-8">
            {risk.districts.slice().sort((a: any, b: any) => (b.supply_index || 0) - (a.supply_index || 0)).slice(0, 6).map((d: any) => (
              <div key={d.district_id} className="card">
                <div className="flex justify-between items-start"><h3 className="font-bold flex gap-1 items-center"><MapPin size={16} className="text-secondary" />{d.district}</h3><RiskBadge level={d.risk_level} /></div>
                <p className="text-sm text-muted mt-2">{d.state} · Supply index <b className="text-ink">{d.supply_index}</b> · Price forecast {d.predicted_price_change_pct > 0 ? '+' : ''}{d.predicted_price_change_pct}%</p>
                <p className="text-xs text-muted mt-2 line-clamp-3">{d.factors?.[0]}</p>
              </div>))}
          </div>) : <p className="text-muted mt-6">Backend not reachable — start it to load district risk.</p>}
        {compare.length > 0 && (
          <div className="card mt-8 overflow-x-auto"><h3 className="font-bold mb-3 flex items-center gap-2"><Store size={18} /> Mandi comparison (latest modal price)</h3>
            <table className="w-full text-sm"><thead><tr className="text-left text-muted border-b">
              <th className="py-2">Mandi</th><th>District</th><th>Latest ₹/quintal</th><th>30-day avg</th><th>Arrivals t/day</th><th>14-day forecast</th></tr></thead>
              <tbody>{compare.slice(0, 8).map((m: any) => (
                <tr key={m.market_id} className="border-b last:border-0"><td className="py-2 font-medium">{m.market}</td><td>{m.district}</td>
                  <td>{inr(m.latest_modal_price)}</td><td>{inr(m.avg_price_30d)}</td><td>{m.avg_arrivals_14d_t}</td>
                  <td>{inr(m.forecast_price_14d_avg)} <span className={m.forecast_change_pct < 0 ? 'text-red-600' : 'text-emerald-700'}>({m.forecast_change_pct}%)</span></td></tr>))}
              </tbody></table></div>)}
      </section>

      <section className="bg-white border-y border-emerald-900/10"><div className="max-w-7xl mx-auto px-4 py-16 grid md:grid-cols-2 gap-8">
        <div><h2 className="text-2xl font-extrabold flex gap-2 items-center"><Users className="text-secondary" /> For farmers</h2>
          <ul className="mt-4 space-y-2 text-muted list-disc pl-5">
            <li>Register farms and tomato sowing in minutes, in Telugu or English</li>
            <li>See local mandi prices and 7/14/30-day price forecasts with uncertainty ranges</li>
            <li>Get early oversupply alerts with reasons — and practical next steps, never orders</li>
            <li>Compare nearby mandis before deciding where to sell</li></ul></div>
        <div><h2 className="text-2xl font-extrabold flex gap-2 items-center"><BarChart3 className="text-secondary" /> For agricultural officers</h2>
          <ul className="mt-4 space-y-2 text-muted list-disc pl-5">
            <li>District map of registered acreage, expected harvest and supply risk</li>
            <li>Harvest calendar showing where supply peaks will concentrate</li>
            <li>Mandi comparison across Telangana and Andhra Pradesh</li>
            <li>Exportable district / risk / price reports (CSV, printable PDF)</li></ul></div>
      </div></section>

      <section className="max-w-7xl mx-auto px-4 py-16 grid md:grid-cols-2 gap-8">
        <div><h2 className="text-2xl font-extrabold">Supported regions</h2>
          <p className="text-muted mt-3">Telangana and Andhra Pradesh — Hyderabad, Vikarabad, Mahabubnagar, Warangal, Karimnagar, Nalgonda, Anantapur, Kurnool, Chittoor (Madanapalle), Guntur, Krishna and YSR Kadapa districts in this build.</p></div>
        <div><h2 className="text-2xl font-extrabold flex gap-2 items-center"><CloudRain className="text-secondary" /> Data & methodology</h2>
          <p className="text-muted mt-3">Designed for AGMARKNET prices/arrivals, DES production history, IMD weather, eNAM supplementary data and first-party farmer registrations. CSV import works today; live government APIs need official credentials. Models are validated on chronological splits against seasonal-naive and historical-yield baselines — metrics are published in the repo, on labelled sample data until real data lands.</p></div>
      </section>

      <section id="faq" className="max-w-4xl mx-auto px-4 pb-16">
        <h2 className="text-3xl font-extrabold mb-6">FAQ</h2>
        {faqs.map(([q, a], i) => (
          <div key={q} className="card mb-3 !p-0 overflow-hidden">
            <button className="w-full flex justify-between items-center px-5 py-4 font-semibold text-left" onClick={() => setOpenFaq(openFaq === i ? -1 : i)}>
              {q}<ChevronDown className={openFaq === i ? 'rotate-180 transition' : 'transition'} /></button>
            {openFaq === i && <p className="px-5 pb-4 text-muted text-sm">{a}</p>}
          </div>))}
      </section>

      <footer className="bg-primary text-emerald-50">
        <div className="max-w-7xl mx-auto px-4 py-10 flex flex-col md:flex-row justify-between gap-4">
          <div><p className="font-extrabold flex gap-2 items-center"><Sprout /> CROPCAST AI</p>
            <p className="text-sm text-emerald-100/80 mt-1">Predict the crop glut before the harvest. P04 — Early Warning for a Crop Glut.</p></div>
          <p className="text-sm text-emerald-100/80">Contact: hello@cropcast-ai.example<br />Demo build — sample data labelled throughout. No government partnership or endorsement is claimed.</p>
        </div>
      </footer>
    </div>
  )
}
function DatabaseIcon(props: any) { return <BarChart3 {...props} /> }
