import { useEffect, useState } from 'react'
import { Home, Tractor, Store, TrendingUp, Bell, Plus, Pencil, Trash2, CloudRain, CalendarDays, MessageCircleQuestion } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend, Area, ComposedChart } from 'recharts'
import { api, type User } from '../../services/api'
import { strings, type Lang } from '../../localization/strings'
import { SampleBadge, RiskBadge, Loading, ErrorBox, Empty, inr } from '../../components/ui'
import AskCropcast from '../../components/AskCropcast'

export default function FarmerApp({ user, lang }: { user: User; lang: Lang }) {
  const t = strings[lang]
  const [tab, setTab] = useState('home')
  const [dash, setDash] = useState<any>(null)
  const [ref, setRef] = useState<any>(null)
  const [err, setErr] = useState('')
  const load = () => api('/api/farmer/dashboard').then(setDash).catch(e => setErr(e.message))
  useEffect(() => { load(); api('/api/reference').then(setRef).catch(() => {}) }, [])
  if (err) return <ErrorBox msg={err} />
  if (!dash) return <Loading />
  const tabs = [['home', t.home, Home], ['farms', t.myFarms, Tractor], ['markets', t.markets, Store],
                ['forecast', t.forecast, TrendingUp], ['alerts', t.alerts, Bell],
                ['ask', lang === 'te' ? 'CROPCAST ని అడగండి' : 'Ask CROPCAST', MessageCircleQuestion]] as const
  return (
    <div>
      <div className="flex items-center gap-3 flex-wrap mb-5">
        <h1 className="text-2xl font-extrabold">{t.welcome}, {user.full_name}</h1><SampleBadge text={t.sampleNote} />
      </div>
      <div className="flex gap-2 overflow-x-auto pb-2 mb-4 no-print">
        {tabs.map(([id, label, Icon]) => (
          <button key={id} onClick={() => setTab(id)}
            className={`flex items-center gap-2 px-4 py-2 rounded-full font-semibold whitespace-nowrap ${tab === id ? 'bg-primary text-white' : 'bg-white border border-emerald-900/10'}`}>
            <Icon size={16} />{label}</button>))}
      </div>
      {tab === 'home' && <HomeTab dash={dash} t={t} go={setTab} />}
      {tab === 'farms' && <FarmsTab dash={dash} t={t} reload={load} refData={ref} />}
      {tab === 'markets' && <MarketsTab t={t} refData={ref} />}
      {tab === 'forecast' && <ForecastTab t={t} refData={ref} />}
      {tab === 'alerts' && <AlertsTab dash={dash} t={t} lang={lang} />}
      {tab === 'ask' && <AskCropcast lang={lang} />}
    </div>
  )
}

function HomeTab({ dash, t, go }: any) {
  const risk = dash.regional_risk
  const nextCrop = dash.crops[0]
  return (
    <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
      <div className="card"><p className="text-muted text-sm">{t.myFarms}</p>
        <p className="text-3xl font-extrabold mt-1">{dash.farms.length}</p>
        <button className="text-primary font-semibold text-sm mt-2" onClick={() => go('farms')}>Manage →</button></div>
      <div className="card"><p className="text-muted text-sm">{t.myCrops}</p>
        <p className="text-3xl font-extrabold mt-1">{dash.crops.length}</p>
        <p className="text-xs text-muted">{dash.crops.map((c: any) => `${c.variety} · ${c.cultivated_area} ${c.area_unit}`).join(' | ') || '—'}</p></div>
      <div className="card"><p className="text-muted text-sm flex gap-1 items-center"><CalendarDays size={14} />{t.expectedHarvest}</p>
        <p className="text-xl font-extrabold mt-1">{nextCrop?.expected_harvest_date || '—'}</p>
        <p className="text-xs text-muted">{nextCrop ? `~${nextCrop.expected_production_t} t expected (estimated)` : ''}</p></div>
      <div className="card"><p className="text-muted text-sm">{t.localPrice} — {dash.local_market?.name}</p>
        <p className="text-3xl font-extrabold mt-1">{inr(dash.latest_price?.modal_price)}<span className="text-sm text-muted"> {t.perQuintal}</span></p>
        <p className="text-xs text-muted">{dash.latest_price?.date} · {dash.latest_price?.source} · 14-day forecast avg {inr(dash.price_forecast?.predicted_avg)} ({dash.price_forecast?.change_vs_recent_pct}%)</p></div>
      <div className="card"><p className="text-muted text-sm">{t.supplyRisk} — {risk?.district}</p>
        <div className="mt-2">{risk && <RiskBadge level={risk.risk_level} />}</div>
        <p className="text-xs text-muted mt-2">Supply index {risk?.supply_index} · {t.compareMandis}</p>
        <button className="text-primary font-semibold text-sm mt-1" onClick={() => go('alerts')}>{t.latestAlerts} →</button></div>
      <div className="card"><p className="text-muted text-sm flex gap-1 items-center"><CloudRain size={14} />{t.weather} ({dash.weather?.date})</p>
        <p className="text-xl font-extrabold mt-1">{dash.weather?.temperature_avg}°C · {dash.weather?.rainfall_mm} mm</p>
        <p className="text-xs text-muted">Humidity {dash.weather?.humidity}% · {dash.weather?.source}</p></div>
      <div className="card sm:col-span-2 lg:col-span-3">
        <h3 className="font-bold mb-3">{t.latestAlerts}</h3>
        {dash.alerts.length ? dash.alerts.map((a: any) => (
          <div key={a.id} className="flex gap-3 items-start border-b last:border-0 py-3">
            <RiskBadge level={a.risk_level} />
            <div><p className="font-semibold">{a.district} — supply index {a.supply_index}</p>
              <p className="text-sm text-muted">{a.reason}</p></div></div>))
          : <p className="text-muted">No active alerts.</p>}
      </div>
    </div>
  )
}

function FarmsTab({ dash, t, reload, refData }: any) {
  const [farmForm, setFarmForm] = useState<any>(null)
  const [cropForm, setCropForm] = useState<any>(null)
  const [msg, setMsg] = useState('')
  const districts = refData?.states?.flatMap((s: any) => s.districts.map((d: any) => ({ ...d, state: s.name }))) || []
  async function saveFarm(e: any) {
    e.preventDefault()
    const body = { ...farmForm, land_area: Number(farmForm.land_area || 0) }
    if (farmForm.id) await api(`/api/farms/${farmForm.id}`, { method: 'PUT', body: JSON.stringify(body) })
    else await api('/api/farms', { method: 'POST', body: JSON.stringify(body) })
    setFarmForm(null); setMsg('Farm saved.'); reload()
  }
  async function saveCrop(e: any) {
    e.preventDefault()
    const body = { ...cropForm, farm_id: Number(cropForm.farm_id), cultivated_area: Number(cropForm.cultivated_area),
                   estimated_yield_t_ha: Number(cropForm.estimated_yield_t_ha || 24) }
    if (cropForm.id) await api(`/api/crops/registrations/${cropForm.id}`, { method: 'PUT', body: JSON.stringify(body) })
    else await api('/api/crops/registrations', { method: 'POST', body: JSON.stringify(body) })
    setCropForm(null); setMsg('Crop registered — expected production = area (ha) × yield (t/ha).'); reload()
  }
  const ha = cropForm ? (cropForm.area_unit === 'hectare' ? Number(cropForm.cultivated_area || 0)
    : Number(cropForm.cultivated_area || 0) * 0.404686) : 0
  return (
    <div className="space-y-6">
      {msg && <div className="card !bg-emerald-50 text-emerald-900">{msg}</div>}
      <section>
        <div className="flex justify-between items-center mb-3"><h2 className="text-xl font-extrabold">{t.myFarms}</h2>
          <button className="btn !py-2" onClick={() => setFarmForm({ area_unit: 'acre', state: 'Telangana', district: 'Vikarabad' })}><Plus size={16} />{t.addFarm}</button></div>
        {farmForm && (
          <form onSubmit={saveFarm} className="card grid sm:grid-cols-3 gap-4 mb-4">
            <div><label className="label">Farm name</label><input className="input" required value={farmForm.name || ''} onChange={e => setFarmForm({ ...farmForm, name: e.target.value })} /></div>
            <div><label className="label">District</label><select className="input" value={farmForm.district} onChange={e => { const d = districts.find((x: any) => x.name === e.target.value); setFarmForm({ ...farmForm, district: e.target.value, state: d?.state }) }}>
              {districts.map((d: any) => <option key={d.id}>{d.name}</option>)}</select></div>
            <div><label className="label">Village</label><input className="input" value={farmForm.village || ''} onChange={e => setFarmForm({ ...farmForm, village: e.target.value })} /></div>
            <div><label className="label">Land area</label><input className="input" type="number" step="0.1" value={farmForm.land_area || ''} onChange={e => setFarmForm({ ...farmForm, land_area: e.target.value })} /></div>
            <div><label className="label">Unit</label><select className="input" value={farmForm.area_unit} onChange={e => setFarmForm({ ...farmForm, area_unit: e.target.value })}><option>acre</option><option>hectare</option></select></div>
            <div><label className="label">Irrigation</label><select className="input" value={farmForm.irrigation_method || 'Drip'} onChange={e => setFarmForm({ ...farmForm, irrigation_method: e.target.value })}><option>Drip</option><option>Borewell</option><option>Canal</option><option>Rainfed</option></select></div>
            <div className="flex gap-2"><button className="btn">{t.save}</button><button type="button" className="btn-ghost" onClick={() => setFarmForm(null)}>{t.cancel}</button></div>
          </form>)}
        <div className="grid sm:grid-cols-2 gap-4">
          {dash.farms.map((f: any) => (
            <div key={f.id} className="card flex justify-between">
              <div><p className="font-bold">{f.name}</p><p className="text-sm text-muted">{f.village}, {f.district}, {f.state} · {f.land_area} {f.area_unit} · {f.irrigation_method}</p></div>
              <div className="flex gap-2">
                <button aria-label="Edit farm" onClick={() => setFarmForm(f)}><Pencil size={17} className="text-secondary" /></button>
                <button aria-label="Delete farm" onClick={async () => { if (confirm('Delete this farm and its crops?')) { await api(`/api/farms/${f.id}`, { method: 'DELETE' }); reload() } }}><Trash2 size={17} className="text-red-600" /></button>
              </div></div>))}
          {!dash.farms.length && <Empty msg="No farms yet — add your first farm." />}
        </div>
      </section>
      <section>
        <div className="flex justify-between items-center mb-3"><h2 className="text-xl font-extrabold">{t.myCrops}</h2>
          <button className="btn !py-2" disabled={!dash.farms.length}
            onClick={() => setCropForm({ farm_id: dash.farms[0]?.id, variety: 'Arka Rakshak', area_unit: 'acre', estimated_yield_t_ha: 24, irrigation_type: 'Drip' })}>
            <Plus size={16} />{t.registerCrop}</button></div>
        {cropForm && (
          <form onSubmit={saveCrop} className="card grid sm:grid-cols-3 gap-4 mb-4">
            <div><label className="label">Farm</label><select className="input" value={cropForm.farm_id} onChange={e => setCropForm({ ...cropForm, farm_id: e.target.value })}>
              {dash.farms.map((f: any) => <option key={f.id} value={f.id}>{f.name}</option>)}</select></div>
            <div><label className="label">Tomato variety</label><input className="input" value={cropForm.variety} onChange={e => setCropForm({ ...cropForm, variety: e.target.value })} /></div>
            <div><label className="label">Cultivated area</label><input className="input" type="number" step="0.1" required value={cropForm.cultivated_area || ''} onChange={e => setCropForm({ ...cropForm, cultivated_area: e.target.value })} /></div>
            <div><label className="label">Unit</label><select className="input" value={cropForm.area_unit} onChange={e => setCropForm({ ...cropForm, area_unit: e.target.value })}><option>acre</option><option>hectare</option></select></div>
            <div><label className="label">Sowing date</label><input className="input" type="date" value={cropForm.sowing_date || ''} onChange={e => setCropForm({ ...cropForm, sowing_date: e.target.value })} /></div>
            <div><label className="label">{t.expectedHarvest}</label><input className="input" type="date" value={cropForm.expected_harvest_date || ''} onChange={e => setCropForm({ ...cropForm, expected_harvest_date: e.target.value })} /></div>
            <div><label className="label">Estimated yield (t/ha)</label><input className="input" type="number" step="0.5" value={cropForm.estimated_yield_t_ha} onChange={e => setCropForm({ ...cropForm, estimated_yield_t_ha: e.target.value })} /></div>
            <div className="card !bg-bg !shadow-none"><p className="text-sm text-muted">Expected production (estimated)</p>
              <p className="font-extrabold text-lg">{(ha * Number(cropForm.estimated_yield_t_ha || 0)).toFixed(1)} tonnes</p>
              <p className="text-xs text-muted">{ha.toFixed(2)} ha × {cropForm.estimated_yield_t_ha} t/ha</p></div>
            <div className="flex gap-2 items-end"><button className="btn">{t.save}</button><button type="button" className="btn-ghost" onClick={() => setCropForm(null)}>{t.cancel}</button></div>
          </form>)}
        <div className="grid sm:grid-cols-2 gap-4">
          {dash.crops.map((c: any) => (
            <div key={c.id} className="card flex justify-between">
              <div><p className="font-bold">🍅 {c.variety} — {c.farm_name}</p>
                <p className="text-sm text-muted">{c.cultivated_area} {c.area_unit} ({c.area_hectares} ha) · sown {c.sowing_date} · harvest {c.expected_harvest_date}</p>
                <p className="text-sm">Expected production: <b>{c.expected_production_t} t</b> <span className="text-xs text-muted">(estimated, self-reported)</span></p></div>
              <div className="flex gap-2">
                <button aria-label="Edit crop" onClick={() => setCropForm(c)}><Pencil size={17} className="text-secondary" /></button>
                <button aria-label="Delete crop" onClick={async () => { if (confirm('Delete this crop registration?')) { await api(`/api/crops/registrations/${c.id}`, { method: 'DELETE' }); reload() } }}><Trash2 size={17} className="text-red-600" /></button>
              </div></div>))}
          {!dash.crops.length && <Empty msg="No tomato crops registered yet." />}
        </div>
      </section>
    </div>
  )
}

function MarketsTab({ t, refData }: any) {
  const [marketId, setMarketId] = useState(8); const [days, setDays] = useState(180)
  const [data, setData] = useState<any>(null); const [compare, setCompare] = useState<any[]>([])
  useEffect(() => { api(`/api/markets/prices?market_id=${marketId}&days=${days}`).then(setData).catch(() => {}) }, [marketId, days])
  useEffect(() => { api('/api/markets/compare').then(setCompare).catch(() => {}) }, [])
  const rows = data?.rows || []
  return (
    <div className="space-y-5">
      <div className="card">
        <div className="flex flex-wrap gap-3 items-end mb-4">
          <div className="flex-1 min-w-[220px]"><label className="label">Mandi</label>
            <select className="input" value={marketId} onChange={e => setMarketId(Number(e.target.value))}>
              {refData?.markets?.map((m: any) => <option key={m.id} value={m.id}>{m.name} ({m.district})</option>)}</select></div>
          <div><label className="label">Period</label>
            <select className="input" value={days} onChange={e => setDays(Number(e.target.value))}>
              <option value={90}>90 days</option><option value={180}>180 days</option><option value={365}>1 year</option><option value={730}>2 years</option></select></div>
          <SampleBadge />
        </div>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={rows}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={40} />
            <YAxis tick={{ fontSize: 11 }} /><Tooltip /><Legend />
            <Line type="monotone" dataKey="modal_price" stroke="#166534" dot={false} name="Modal ₹/quintal" />
            <Line type="monotone" dataKey="min_price" stroke="#a3a3a3" dot={false} name="Min" />
            <Line type="monotone" dataKey="max_price" stroke="#84CC16" dot={false} name="Max" />
          </LineChart></ResponsiveContainer>
        <p className="text-xs text-muted mt-2">{rows.length} daily records · unit {data?.unit} · source {rows[0]?.source}</p>
      </div>
      <div className="card overflow-x-auto"><h3 className="font-bold mb-3">{t.compareMandis}</h3>
        <table className="w-full text-sm"><thead><tr className="text-left text-muted border-b"><th className="py-2">Mandi</th><th>District</th><th>Latest</th><th>30d avg</th><th>Arrivals t/day</th><th>14d forecast</th></tr></thead>
          <tbody>{compare.map((m: any) => <tr key={m.market_id} className="border-b last:border-0">
            <td className="py-2 font-medium">{m.market}</td><td>{m.district}</td><td>{inr(m.latest_modal_price)}</td>
            <td>{inr(m.avg_price_30d)}</td><td>{m.avg_arrivals_14d_t}</td><td>{inr(m.forecast_price_14d_avg)} ({m.forecast_change_pct}%)</td></tr>)}</tbody></table></div>
    </div>
  )
}

function ForecastTab({ t, refData }: any) {
  const [marketId, setMarketId] = useState(8); const [horizon, setHorizon] = useState(14)
  const [fc, setFc] = useState<any>(null)
  useEffect(() => { api(`/api/forecasts/prices?market_id=${marketId}&horizon=${horizon}`).then(setFc).catch(() => {}) }, [marketId, horizon])
  const chart = fc ? [...fc.history.slice(-60).map((h: any) => ({ date: h.date.slice(5), actual: h.modal_price })),
    ...fc.points.map((p: any) => ({ date: p.date.slice(5), predicted: p.predicted, band: [p.lower, p.upper] }))] : []
  return (
    <div className="card">
      <div className="flex flex-wrap gap-3 items-end mb-4">
        <div className="flex-1 min-w-[220px]"><label className="label">Mandi</label>
          <select className="input" value={marketId} onChange={e => setMarketId(Number(e.target.value))}>
            {refData?.markets?.map((m: any) => <option key={m.id} value={m.id}>{m.name}</option>)}</select></div>
        <div className="flex gap-2">{[7, 14, 30].map(h => (
          <button key={h} onClick={() => setHorizon(h)} className={`px-4 py-2.5 rounded-xl font-semibold ${horizon === h ? 'bg-primary text-white' : 'bg-bg border'}`}>{h} days</button>))}</div>
        <SampleBadge />
      </div>
      {fc && <>
        <div className="grid sm:grid-cols-3 gap-4 mb-4">
          <div className="card !bg-bg !shadow-none"><p className="text-sm text-muted">Recent average</p><p className="text-xl font-extrabold">{inr(fc.recent_avg)} {t.perQuintal}</p></div>
          <div className="card !bg-bg !shadow-none"><p className="text-sm text-muted">{t.predicted} avg ({horizon}d)</p><p className="text-xl font-extrabold">{inr(fc.predicted_avg)} ({fc.change_vs_recent_pct}%)</p></div>
          <div className="card !bg-bg !shadow-none"><p className="text-sm text-muted">Model</p><p className="font-bold">{fc.model_version}</p><p className="text-xs text-muted">{fc.interval_type} · {fc.data_points} history points</p></div>
        </div>
        <ResponsiveContainer width="100%" height={320}>
          <ComposedChart data={chart}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={30} />
            <YAxis tick={{ fontSize: 11 }} /><Tooltip /><Legend />
            <Area dataKey="band" stroke="none" fill="#fecaca" name="Uncertainty range" />
            <Line type="monotone" dataKey="actual" stroke="#166534" dot={false} name="Actual (sample)" />
            <Line type="monotone" dataKey="predicted" stroke="#dc2626" strokeDasharray="6 4" dot={false} name="Predicted" />
          </ComposedChart></ResponsiveContainer>
        <p className="text-sm text-muted mt-3">{fc.disclaimer}</p></>}
    </div>
  )
}

function AlertsTab({ dash, t, lang }: any) {
  const [notes, setNotes] = useState<any[]>([])
  const load = () => api('/api/farmer/notifications').then(setNotes).catch(() => {})
  useEffect(() => { load() }, [])
  return (
    <div className="space-y-5">
      <div className="card"><h3 className="font-bold mb-2">{t.supplyRisk}</h3>
        {dash.alerts.map((a: any) => (
          <div key={a.id} className="border-b last:border-0 py-3 flex gap-3 items-start"><RiskBadge level={a.risk_level} />
            <div><p className="font-semibold">{a.district} · supply index {a.supply_index} · price forecast {a.predicted_price_change_pct}%</p>
              <p className="text-sm text-muted">{a.reason}</p>
              <p className="text-sm mt-1">💡 {t.compareMandis} Monitor arrivals and consult your agricultural officer. This is decision support, not a guarantee.</p></div></div>))}
        {!dash.alerts.length && <p className="text-muted">No elevated-risk districts right now.</p>}</div>
      <div className="card"><h3 className="font-bold mb-2">{t.notifications}</h3>
        {notes.map((n: any) => (
          <div key={n.id} className={`border-b last:border-0 py-3 ${n.status === 'unread' ? '' : 'opacity-60'}`}>
            <p className="font-semibold">{n.title}</p>
            <p className="text-sm text-muted">{lang === 'te' ? n.message_te : n.message_en}</p>
            {n.status === 'unread' && <button className="text-primary text-sm font-semibold mt-1"
              onClick={async () => { await api(`/api/farmer/notifications/${n.id}/read`, { method: 'POST' }); load() }}>Mark read</button>}
          </div>))}
        {!notes.length && <p className="text-muted">No notifications yet.</p>}</div>
    </div>
  )
}
