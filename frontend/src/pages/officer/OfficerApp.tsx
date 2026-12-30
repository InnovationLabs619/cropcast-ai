import { useEffect, useState } from 'react'
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet'
import { Download, Printer } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, LineChart, Line, Legend } from 'recharts'
import { api, downloadCsv } from '../../services/api'
import { SampleBadge, RiskBadge, Stat, Loading, ErrorBox, inr } from '../../components/ui'
import AskCropcast from '../../components/AskCropcast'
import type { Lang } from '../../localization/strings'

const riskColor = (l: string) => l === 'HIGH' ? '#dc2626' : l === 'MODERATE' ? '#f59e0b' : '#16a34a'

export default function OfficerApp({ lang = 'en' }: { lang?: Lang }) {
  const [tab, setTab] = useState('overview')
  const [ov, setOv] = useState<any>(null); const [districts, setDistricts] = useState<any[]>([])
  const [calendar, setCalendar] = useState<any[]>([]); const [compare, setCompare] = useState<any[]>([])
  const [ref, setRef] = useState<any>(null); const [err, setErr] = useState('')
  const [selected, setSelected] = useState<any>(null)
  useEffect(() => {
    api('/api/officer/overview').then(setOv).catch(e => setErr(e.message))
    api('/api/officer/districts').then(setDistricts).catch(() => {})
    api('/api/officer/harvest-calendar').then(setCalendar).catch(() => {})
    api('/api/markets/compare').then(setCompare).catch(() => {})
    api('/api/reference').then(setRef).catch(() => {})
  }, [])
  if (err) return <ErrorBox msg={err} />
  if (!ov) return <Loading />
  const tabs = [['overview', 'Overview & Map'], ['districts', 'District Analysis'], ['calendar', 'Harvest Calendar'], ['compare', 'Market Comparison'], ['reports', 'Reports'], ['ask', 'Ask CROPCAST']]
  return (
    <div>
      <div className="flex items-center gap-3 flex-wrap mb-5">
        <h1 className="text-2xl font-extrabold">Agricultural Officer Dashboard</h1><SampleBadge />
        <span className="text-sm text-muted">Forecast generated {ov.forecast_generated_at} · mandi data to {ov.mandi_data_latest_date}</span>
      </div>
      <div className="flex gap-2 overflow-x-auto pb-2 mb-4 no-print">
        {tabs.map(([id, label]) => <button key={id} onClick={() => setTab(id)}
          className={`px-4 py-2 rounded-full font-semibold whitespace-nowrap ${tab === id ? 'bg-primary text-white' : 'bg-white border border-emerald-900/10'}`}>{label}</button>)}
      </div>

      {tab === 'overview' && (
        <div className="space-y-5">
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
            <Stat label="Registered farmers" value={ov.registered_farmers} sub="self-reported registrations" />
            <Stat label="Registered farms" value={ov.registered_farms} />
            <Stat label="Registered tomato area" value={`${ov.total_registered_area_ha} ha`} sub="coverage incomplete — not district totals" />
            <Stat label="Expected registered production" value={`${ov.predicted_registered_production_t} t`} sub="estimated from registrations" />
            <Stat label="Districts at elevated risk" value={ov.districts_elevated_risk} sub={ov.high_risk_districts.length ? `HIGH: ${ov.high_risk_districts.join(', ')}` : 'no HIGH districts'} />
            <Stat label="Mandis covered" value={ov.markets_covered} sub={`data to ${ov.mandi_data_latest_date}`} />
          </div>
          <div className="card">
            <h3 className="font-bold mb-1">District supply-risk map — Telangana & Andhra Pradesh</h3>
            <p className="text-xs text-muted mb-3">District markers coloured by risk (approximate district HQ coordinates); small dots are mandis. Click a district for detail.</p>
            <MapContainer center={[16.2, 78.8]} zoom={7} style={{ height: 460, borderRadius: 12 }}>
              <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="© OpenStreetMap contributors" />
              {ov.risks.map((r: any) => (
                <CircleMarker key={r.district_id} center={[r.latitude, r.longitude]} radius={14}
                  pathOptions={{ color: riskColor(r.risk_level), fillColor: riskColor(r.risk_level), fillOpacity: 0.55 }}
                  eventHandlers={{ click: () => setSelected(r) }}>
                  <Popup><b>{r.district}</b> ({r.state})<br />Risk: {r.risk_level} · Supply index {r.supply_index}<br />
                    Forecast arrivals {r.forecast_arrivals_t_day} t/day vs seasonal median {r.seasonal_median_t_day}<br />
                    Registered: {r.registered_area_ha} ha, ~{r.registered_production_t} t</Popup>
                </CircleMarker>))}
              {ref?.markets?.map((m: any) => (
                <CircleMarker key={m.id} center={[m.latitude, m.longitude]} radius={4}
                  pathOptions={{ color: '#17251C', fillColor: '#84CC16', fillOpacity: 0.9 }}>
                  <Popup><b>{m.name}</b><br />{m.district}, {m.state}</Popup></CircleMarker>))}
            </MapContainer>
            {selected && <div className="mt-4 card !bg-bg !shadow-none">
              <div className="flex gap-3 items-center"><h4 className="font-bold">{selected.district}, {selected.state}</h4><RiskBadge level={selected.risk_level} /></div>
              <p className="text-sm text-muted mt-2">{selected.explanation}</p>
              <p className="text-sm mt-1">💡 {selected.recommendation}</p>
              <p className="text-xs text-muted mt-2">Data coverage: {selected.data_coverage} · Model {selected.model_version}</p></div>}
          </div>
          <div className="card overflow-x-auto"><h3 className="font-bold mb-3">District risk table</h3>
            <table className="w-full text-sm"><thead><tr className="text-left text-muted border-b">
              <th className="py-2">District</th><th>Risk</th><th>Supply index</th><th>Forecast arrivals</th><th>Seasonal median</th><th>p75 / p90</th><th>Price forecast</th><th>Registered ha</th></tr></thead>
              <tbody>{ov.risks.map((r: any) => <tr key={r.district_id} className="border-b last:border-0 cursor-pointer hover:bg-bg" onClick={() => setSelected(r)}>
                <td className="py-2 font-medium">{r.district}</td><td><RiskBadge level={r.risk_level} /></td><td>{r.supply_index}</td>
                <td>{r.forecast_arrivals_t_day} t/day</td><td>{r.seasonal_median_t_day}</td><td>{r.seasonal_p75_t_day} / {r.seasonal_p90_t_day}</td>
                <td>{r.predicted_price_change_pct}%</td><td>{r.registered_area_ha}</td></tr>)}</tbody></table></div>
        </div>)}

      {tab === 'districts' && (
        <div className="space-y-5">
          <div className="card"><h3 className="font-bold mb-3">Registered area & expected production by district</h3>
            <ResponsiveContainer width="100%" height={300}><BarChart data={districts}>
              <CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="district" tick={{ fontSize: 11 }} interval={0} angle={-25} textAnchor="end" height={60} />
              <YAxis tick={{ fontSize: 11 }} /><Tooltip /><Legend />
              <Bar dataKey="registered_area_ha" fill="#15803D" name="Registered area (ha)" />
              <Bar dataKey="registered_expected_production_t" fill="#84CC16" name="Expected production (t)" />
            </BarChart></ResponsiveContainer>
            <p className="text-xs text-muted">Self-reported registrations only — coverage incomplete, not extrapolated to district totals.</p></div>
          <div className="grid md:grid-cols-2 gap-5">{districts.map((d: any) => (
            <div key={d.district_id} className="card">
              <h4 className="font-bold">{d.district}, {d.state}</h4>
              <p className="text-sm text-muted mt-1">Registrations {d.registrations} · {d.registered_area_ha} ha · ~{d.registered_expected_production_t} t expected ·
                baseline next-season production {d.baseline_next_season_t?.toLocaleString('en-IN')} t ({d.model_version})</p>
              <ResponsiveContainer width="100%" height={140}><LineChart data={d.historical_production_t}>
                <XAxis dataKey="year" tick={{ fontSize: 11 }} /><YAxis tick={{ fontSize: 11 }} /><Tooltip />
                <Line type="monotone" dataKey="production_t" stroke="#166534" name="Production t (sample history)" /></LineChart></ResponsiveContainer>
              <p className="text-xs text-muted">{d.note}</p></div>))}
          </div>
        </div>)}

      {tab === 'calendar' && (
        <div className="card"><h3 className="font-bold mb-1">Expected harvest calendar (from registrations)</h3>
          <p className="text-xs text-muted mb-3">Concentration of expected harvest = where supply peaks will form. Estimated dates, self-reported.</p>
          <ResponsiveContainer width="100%" height={320}><BarChart data={calendar}>
            <CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="month" /><YAxis /><Tooltip /><Legend />
            <Bar dataKey="expected_production_t" fill="#dc2626" name="Expected production (t)" />
            <Bar dataKey="registrations" fill="#15803D" name="Registrations" /></BarChart></ResponsiveContainer>
          <table className="w-full text-sm mt-4"><thead><tr className="text-left text-muted border-b"><th className="py-2">Month</th><th>Registrations</th><th>Area ha</th><th>Expected t</th><th>By district (t)</th></tr></thead>
            <tbody>{calendar.map((c: any) => <tr key={c.month} className="border-b last:border-0"><td className="py-2 font-medium">{c.month}</td>
              <td>{c.registrations}</td><td>{c.area_ha}</td><td>{c.expected_production_t}</td>
              <td className="text-xs">{Object.entries(c.by_district_t).map(([d, v]) => `${d}: ${v}`).join(' · ')}</td></tr>)}</tbody></table></div>)}

      {tab === 'compare' && (
        <div className="card overflow-x-auto"><h3 className="font-bold mb-3">Mandi comparison — Telangana & Andhra Pradesh</h3>
          <table className="w-full text-sm"><thead><tr className="text-left text-muted border-b">
            <th className="py-2">Mandi</th><th>District</th><th>State</th><th>Latest ₹/q</th><th>30d avg</th><th>Arrivals t/day</th><th>14d forecast</th><th>Change</th></tr></thead>
            <tbody>{compare.map((m: any) => <tr key={m.market_id} className="border-b last:border-0">
              <td className="py-2 font-medium">{m.market}</td><td>{m.district}</td><td>{m.state}</td><td>{inr(m.latest_modal_price)}</td>
              <td>{inr(m.avg_price_30d)}</td><td>{m.avg_arrivals_14d_t}</td><td>{inr(m.forecast_price_14d_avg)}</td>
              <td className={m.forecast_change_pct < 0 ? 'text-red-600 font-semibold' : 'text-emerald-700'}>{m.forecast_change_pct}%</td></tr>)}</tbody></table>
          <p className="text-xs text-muted mt-2">Source: SAMPLE_DEMO until real AGMARKNET data is imported.</p></div>)}

      {tab === 'reports' && (
        <div className="card space-y-4"><h3 className="font-bold">Export reports</h3>
          {[['risk', 'District oversupply-risk report'], ['registrations', 'Farmer registration summary'], ['prices', 'Mandi price trends']].map(([id, label]) => (
            <div key={id} className="flex justify-between items-center border-b last:border-0 pb-3">
              <span>{label} <span className="text-muted text-sm">(CSV, sample-labelled)</span></span>
              <button className="btn !py-2" onClick={() => downloadCsv(`/api/officer/reports?report=${id}`, `cropcast-${id}-report.csv`)}>
                <Download size={16} /> CSV</button></div>))}
          <div className="flex justify-between items-center">
            <span>Printable dashboard report <span className="text-muted text-sm">(browser print → PDF)</span></span>
            <button className="btn-ghost !py-2" onClick={() => window.print()}><Printer size={16} /> Print / PDF</button></div>
        </div>)}
      {tab === 'ask' && <AskCropcast lang={lang} />}
    </div>
  )
}
