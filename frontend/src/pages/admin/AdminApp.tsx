import { useEffect, useState } from 'react'
import { Upload, Play, RefreshCw, CheckCircle2 } from 'lucide-react'
import { api, apiForm } from '../../services/api'
import { SampleBadge, Stat, Loading, ErrorBox } from '../../components/ui'

export default function AdminApp() {
  const [tab, setTab] = useState('import')
  const [users, setUsers] = useState<any[]>([]); const [imports, setImports] = useState<any[]>([])
  const [quality, setQuality] = useState<any>(null); const [models, setModels] = useState<any>(null)
  const [err, setErr] = useState(''); const [msg, setMsg] = useState('')
  const load = () => {
    api('/api/admin/users').then(setUsers).catch(e => setErr(e.message))
    api('/api/admin/imports').then(setImports).catch(() => {})
    api('/api/admin/data-quality').then(setQuality).catch(() => {})
    api('/api/admin/model-evaluation').then(setModels).catch(() => {})
  }
  useEffect(load, [])
  if (err) return <ErrorBox msg={err} />
  const tabs = [['import', 'CSV Import'], ['users', 'Users & Officers'], ['quality', 'Data Quality'], ['models', 'Models & Alerts']]
  return (
    <div>
      <div className="flex items-center gap-3 flex-wrap mb-5"><h1 className="text-2xl font-extrabold">Admin Dashboard</h1><SampleBadge /></div>
      {msg && <div className="card !bg-emerald-50 text-emerald-900 mb-4 flex gap-2 items-center"><CheckCircle2 size={18} />{msg}</div>}
      <div className="flex gap-2 overflow-x-auto pb-2 mb-4 no-print">
        {tabs.map(([id, label]) => <button key={id} onClick={() => setTab(id)}
          className={`px-4 py-2 rounded-full font-semibold whitespace-nowrap ${tab === id ? 'bg-primary text-white' : 'bg-white border border-emerald-900/10'}`}>{label}</button>)}
      </div>
      {tab === 'import' && <ImportTab imports={imports} reload={load} setMsg={setMsg} />}
      {tab === 'users' && (
        <div className="card overflow-x-auto"><h3 className="font-bold mb-3">Users ({users.length})</h3>
          <table className="w-full text-sm"><thead><tr className="text-left text-muted border-b">
            <th className="py-2">Name</th><th>Email</th><th>Role</th><th>District</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>{users.map((u: any) => <tr key={u.id} className="border-b last:border-0">
              <td className="py-2 font-medium">{u.full_name}</td><td>{u.email}</td><td>{u.role}</td><td>{u.district || '—'}</td>
              <td>{u.verification_status === 'pending' ? <span className="text-amber-700 font-bold">pending approval</span> : u.verification_status}</td>
              <td className="flex gap-2 py-1">
                {u.verification_status === 'pending' && <button className="btn !py-1 !px-3 text-sm"
                  onClick={async () => { await api(`/api/admin/users/${u.id}/approve`, { method: 'POST' }); setMsg(`Approved ${u.full_name}`); load() }}>Approve officer</button>}
                <select className="input !w-auto !py-1 text-sm" value={u.role}
                  onChange={async e => { await api(`/api/admin/users/${u.id}/role`, { method: 'POST', body: JSON.stringify({ role: e.target.value }) }); load() }}>
                  <option>farmer</option><option>officer</option><option>admin</option></select>
              </td></tr>)}</tbody></table></div>)}
      {tab === 'quality' && (quality ? (
        <div className="space-y-5">
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
            <Stat label="Price rows" value={quality.price_rows.toLocaleString('en-IN')} sub={`${quality.earliest_price_date} → ${quality.latest_price_date}`} />
            <Stat label="Arrival rows" value={quality.arrival_rows.toLocaleString('en-IN')} />
            <Stat label="Production / weather rows" value={`${quality.production_rows} / ${quality.weather_rows}`} />
            <Stat label="Farmer registrations" value={quality.farmer_registrations} sub={quality.registration_coverage} />
          </div>
          <div className="card"><h3 className="font-bold mb-2">Sources</h3>
            <pre className="text-sm bg-bg rounded-xl p-4 overflow-x-auto">{JSON.stringify(quality.price_sources, null, 2)}</pre>
            <p className="text-sm text-muted mt-3">{quality.data_label}. Import real AGMARKNET/DES/IMD CSVs to replace sample data; provenance (source + import time) is stored per row.</p></div>
          <div className="card"><h3 className="font-bold mb-2">Expected CSV schemas</h3>
            <pre className="text-sm bg-bg rounded-xl p-4 overflow-x-auto">{JSON.stringify(quality.schemas, null, 2)}</pre></div>
        </div>) : <Loading />)}
      {tab === 'models' && <ModelsTab models={models} reload={load} setMsg={setMsg} />}
    </div>
  )
}

function ImportTab({ imports, reload, setMsg }: any) {
  const [dataset, setDataset] = useState('mandi_prices'); const [source, setSource] = useState('AGMARKNET_CSV')
  const [file, setFile] = useState<File | null>(null); const [result, setResult] = useState<any>(null)
  const [busy, setBusy] = useState(false)
  async function run(preview: boolean) {
    if (!file) return
    setBusy(true)
    const form = new FormData(); form.append('dataset_type', dataset); form.append('source', source)
    form.append('preview_only', String(preview)); form.append('file', file)
    try {
      const r = await apiForm('/api/admin/import', form); setResult(r)
      if (!preview && r.rows_imported) { setMsg(`Imported ${r.rows_imported} rows from ${file.name}`); reload() }
    } catch (e: any) { setResult({ errors: [{ row: 0, error: e.message }] }) } finally { setBusy(false) }
  }
  return (
    <div className="space-y-5">
      <div className="card">
        <h3 className="font-bold mb-1">Import agricultural CSV</h3>
        <p className="text-sm text-muted mb-4">AGMARKNET prices/arrivals, DES production, IMD weather. Validation, duplicate detection and per-row errors — invalid rows are reported, never silently dropped. Templates in <code>ml/datasets/sample/</code>.</p>
        <div className="grid sm:grid-cols-4 gap-4 items-end">
          <div><label className="label">Dataset</label><select className="input" value={dataset} onChange={e => setDataset(e.target.value)}>
            <option value="mandi_prices">Mandi prices</option><option value="mandi_arrivals">Mandi arrivals</option>
            <option value="production_history">Production history (DES)</option><option value="weather">Weather (IMD)</option></select></div>
          <div><label className="label">Source label</label><input className="input" value={source} onChange={e => setSource(e.target.value)} /></div>
          <div><label className="label">CSV file</label><input className="input" type="file" accept=".csv" onChange={e => setFile(e.target.files?.[0] || null)} /></div>
          <div className="flex gap-2">
            <button className="btn-ghost" disabled={!file || busy} onClick={() => run(true)}>Preview</button>
            <button className="btn" disabled={!file || busy} onClick={() => run(false)}><Upload size={16} /> Import</button></div>
        </div>
        {result && <div className="mt-5">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <Stat label="Rows total" value={result.rows_total ?? 0} /><Stat label={result.preview_only ? 'Would import' : 'Imported'} value={result.rows_imported ?? 0} />
            <Stat label="Duplicates" value={result.rows_duplicate ?? 0} /><Stat label="Rejected" value={result.rows_rejected ?? 0} />
          </div>
          {result.errors?.length > 0 && <div className="mt-4 card !bg-red-50 border-red-200">
            <p className="font-bold text-red-800 mb-2">Row errors ({result.errors.length})</p>
            <ul className="text-sm text-red-800 space-y-1 max-h-48 overflow-y-auto">
              {result.errors.map((e: any, i: number) => <li key={i}>Row {e.row}: {e.error}</li>)}</ul></div>}
          {result.preview?.length > 0 && <pre className="text-xs bg-bg rounded-xl p-4 mt-4 overflow-x-auto">{JSON.stringify(result.preview, null, 2)}</pre>}
        </div>}
      </div>
      <div className="card overflow-x-auto"><h3 className="font-bold mb-3">Import history</h3>
        {imports.length ? <table className="w-full text-sm"><thead><tr className="text-left text-muted border-b">
          <th className="py-2">When</th><th>File</th><th>Dataset</th><th>Source</th><th>Imported</th><th>Rejected</th><th>Duplicates</th></tr></thead>
          <tbody>{imports.map((i: any) => <tr key={i.id} className="border-b last:border-0">
            <td className="py-2">{String(i.created_at).slice(0, 19)}</td><td>{i.filename}</td><td>{i.dataset_type}</td>
            <td>{i.source}</td><td>{i.rows_imported}</td><td>{i.rows_rejected}</td><td>{i.rows_duplicate}</td></tr>)}</tbody></table>
          : <p className="text-muted text-sm">No CSV imports yet — running on labelled SAMPLE_DEMO seed.</p>}</div>
    </div>
  )
}

function ModelsTab({ models, reload, setMsg }: any) {
  const [busy, setBusy] = useState(false); const [trainResult, setTrainResult] = useState<any>(null)
  async function train() {
    setBusy(true)
    try { const r = await api('/api/admin/models/train', { method: 'POST' }); setTrainResult(r); setMsg('Models trained & evaluated (sample data)'); reload() }
    catch (e: any) { setMsg(e.message) } finally { setBusy(false) }
  }
  return (
    <div className="space-y-5">
      <div className="card flex flex-wrap gap-3 items-center justify-between">
        <div><h3 className="font-bold">Model training & evaluation</h3>
          <p className="text-sm text-muted">Serving model: <b>{models?.serving_model}</b>. {models?.note} A trained model never auto-replaces the serving baseline.</p></div>
        <div className="flex gap-2">
          <button className="btn" disabled={busy} onClick={train}><Play size={16} /> {busy ? 'Training…' : 'Train models'}</button>
          <button className="btn-ghost" onClick={async () => { const r = await api('/api/admin/alerts/regenerate', { method: 'POST' }); setMsg(`Alerts regenerated: ${r.elevated_districts} elevated districts`) }}>
            <RefreshCw size={16} /> Regenerate alerts</button></div>
      </div>
      <div className="card"><h3 className="font-bold mb-2">Alert thresholds (risk engine)</h3>
        <ul className="text-sm text-muted list-disc pl-5 space-y-1">
          <li><b>LOW</b> — forecast arrivals within normal seasonal range.</li>
          <li><b>MODERATE</b> — forecast arrivals above historical seasonal 75th percentile.</li>
          <li><b>HIGH</b> — above 90th percentile <i>and</i> price forecast falling &gt;2% (never supply alone).</li>
          <li>Supply Index = forecast arrivals ÷ seasonal median × 100. Deterministic & explainable; not a probability.</li></ul></div>
      {trainResult && <div className="card"><h3 className="font-bold mb-2">Latest training run</h3>
        <p className="text-sm text-amber-800 bg-amber-50 rounded-xl p-3 mb-3">{trainResult.warning}</p>
        <pre className="text-xs bg-bg rounded-xl p-4 overflow-x-auto max-h-96 overflow-y-auto">{JSON.stringify(trainResult.results, null, 2)}</pre></div>}
      <div className="card overflow-x-auto"><h3 className="font-bold mb-3">Model runs</h3>
        {models?.runs?.length ? <table className="w-full text-sm"><thead><tr className="text-left text-muted border-b">
          <th className="py-2">Model</th><th>Algorithm</th><th>Trained</th><th>Test period</th><th>Metrics</th></tr></thead>
          <tbody>{models.runs.map((m: any) => <tr key={m.id} className="border-b last:border-0 align-top">
            <td className="py-2 font-medium">{m.model_name}<br /><span className="text-xs text-muted">{m.model_version}{m.is_active ? ' · active' : ''}</span></td>
            <td>{m.algorithm}</td><td>{String(m.trained_at).slice(0, 10)}</td><td className="text-xs">{m.test_period}</td>
            <td><pre className="text-[11px] whitespace-pre-wrap max-w-md">{JSON.stringify(m.metrics, null, 1)}</pre></td></tr>)}</tbody></table>
          : <p className="text-muted text-sm">No model runs yet — click “Train models” (or run scripts/train_models.py).</p>}</div>
    </div>
  )
}
