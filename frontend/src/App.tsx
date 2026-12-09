import { useEffect, useRef, useState } from 'react'
import axios from 'axios'
import { Activity, ArrowDownUp, ArrowRight, BarChart3, Bell, BookOpen, Check, ChevronDown, CircleHelp, Clock3, CloudUpload, Download, FileImage, Filter, Grid2X2, Leaf, Menu, Search, Settings, ShieldCheck, Sprout, Trash2, Upload, X } from 'lucide-react'
import { ResponsiveContainer, AreaChart, Area, BarChart, Bar, CartesianGrid, Cell, Pie, PieChart, Tooltip, XAxis, YAxis } from 'recharts'
import { clearHistory, deleteHistoryRecord, downloadHistoryCsv, downloadReport, getAnalytics, getDashboardStats, getDisease, getDiseases, getHistory, getHistoryRecord, getHealth, predictImage, type AnalyticsData, type DashboardStats, type DiagnosisRecord, type DiseaseEntry, type HealthResponse, type PredictionResponse } from './api'

type Page = 'Dashboard' | 'Detect Disease' | 'Diagnosis History' | 'Disease Library' | 'Analytics' | 'Settings'
const navigation = [
  { name: 'Dashboard' as const, icon: Grid2X2 },
  { name: 'Detect Disease' as const, icon: ScanIcon },
  { name: 'Diagnosis History' as const, icon: Clock3 },
  { name: 'Disease Library' as const, icon: BookOpen },
  { name: 'Analytics' as const, icon: BarChart3 },
]

function ScanIcon({ size = 18 }: { size?: number }) {
  return <span className="scan-icon" style={{ width: size, height: size }}><span /></span>
}

const pageCopy: Record<Page, { title: string; subtitle: string }> = {
  Dashboard: { title: 'Good morning, grower', subtitle: 'A clear view of your plant health activity.' },
  'Detect Disease': { title: 'Detect a disease', subtitle: 'Upload a clear leaf photo to get started.' },
  'Diagnosis History': { title: 'Diagnosis history', subtitle: 'Review and manage your previous analyses.' },
  'Disease Library': { title: 'Disease library', subtitle: 'Learn about common plant conditions and care.' },
  Analytics: { title: 'Analytics', subtitle: 'Understand patterns across your plant health activity.' },
  Settings: { title: 'Settings', subtitle: 'Manage your workspace preferences.' },
}

export default function App() {
  const [page, setPage] = useState<Page>('Dashboard')
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [connectionError, setConnectionError] = useState(false)
  const [mobileMenu, setMobileMenu] = useState(false)

  useEffect(() => {
    getHealth().then(({ data }) => { setHealth(data); setConnectionError(false) }).catch(() => setConnectionError(true))
  }, [])

  const choosePage = (next: Page) => { setPage(next); setMobileMenu(false) }
  const selected = pageCopy[page]

  return <div className="app-shell">
    <aside className={`sidebar ${mobileMenu ? 'sidebar-open' : ''}`}>
      <a className="brand" href="#dashboard" onClick={e => { e.preventDefault(); choosePage('Dashboard') }}><span className="brand-mark"><Sprout size={20} strokeWidth={2.4} /></span><span>AgriScan <b>AI</b></span></a>
      <div className="workspace-switch"><span className="workspace-avatar">G</span><span className="workspace-text"><b>Greenhouse</b><small>Personal workspace</small></span><ChevronDown size={15} /></div>
      <div className="nav-label">WORKSPACE</div>
      <nav className="nav-list" aria-label="Main navigation">
        {navigation.map(({ name, icon: Icon }) => <button key={name} className={`nav-item ${page === name ? 'active' : ''}`} onClick={() => choosePage(name)}><Icon size={18} strokeWidth={1.9} /><span>{name}</span>{name === 'Diagnosis History' && <span className="nav-count">—</span>}</button>)}
      </nav>
      <div className="nav-label tools-label">PREFERENCES</div>
      <button className={`nav-item ${page === 'Settings' ? 'active' : ''}`} onClick={() => choosePage('Settings')}><Settings size={18} strokeWidth={1.9} /><span>Settings</span></button>
      <div className="sidebar-bottom"><div className="model-card"><span className={`model-dot ${health ? 'ready' : ''}`} /><div><b>{connectionError ? 'API unavailable' : health ? 'API connected' : 'Connecting…'}</b><small>{health?.model_available ? 'Model ready' : 'Detection model pending'}</small></div></div><div className="user-row"><div className="user-avatar">G</div><div><b>Grower</b><small>Free workspace</small></div><button className="more-button" aria-label="More profile options"><span>···</span></button></div></div>
    </aside>

    <main className="main-area">
      <header className="topbar"><button className="mobile-menu" aria-label="Open menu" onClick={() => setMobileMenu(!mobileMenu)}><Menu size={19} /></button><div className="breadcrumbs"><span>Workspace</span><span className="crumb-divider">/</span><b>{page}</b></div><div className="top-actions"><span className={`api-pill ${connectionError ? 'api-error' : ''}`}><i />{connectionError ? 'API offline' : health ? 'System online' : 'Connecting'}</span><button className="icon-button" aria-label="Help"><CircleHelp size={18} /></button><button className="icon-button notification-button" aria-label="Notifications"><Bell size={18} /><i /></button><span className="top-avatar">G</span></div></header>
      <section className="page-content">
        <div className="page-heading"><div><p className="eyebrow">{page === 'Dashboard' ? new Intl.DateTimeFormat('en', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'Asia/Kolkata' }).format(new Date()).toUpperCase() : 'YOUR PLANT HEALTH WORKSPACE'}</p><h1>{selected.title}</h1><p className="page-subtitle">{selected.subtitle}</p></div>{page !== 'Settings' && page !== 'Disease Library' && <button className="primary-button" onClick={() => choosePage('Detect Disease')}><Upload size={16} /> New analysis</button>}</div>
        {page === 'Dashboard' && <Dashboard onDetect={() => choosePage('Detect Disease')} onHistory={() => choosePage('Diagnosis History')} />}
        {page === 'Detect Disease' && <Detect modelAvailable={Boolean(health?.model_available) && !connectionError} />}
        {page === 'Diagnosis History' && <History />}
        {page === 'Disease Library' && <Library />}
        {page === 'Analytics' && <Analytics />}
        {page === 'Settings' && <SettingsPage health={health} connectionError={connectionError} />}
      </section>
      <footer className="app-footer"><span>AgriScan AI <span className="footer-dot">·</span> Plant health, made clearer.</span><span>Model status: {health?.model_available ? 'Available' : 'Not configured'}</span></footer>
    </main>
  </div>
}

const CHART_COLORS = ['#5b8b63', '#d39a5b', '#a2b7a0', '#bacab1', '#6f8d79', '#c8ae82']

function ChartEmpty({ text = 'No data yet' }: { text?: string }) { return <div className="data-empty"><span className="empty-icon"><BarChart3 size={20} /></span><b>{text}</b><small>Complete a diagnosis to build this chart.</small></div> }

function Dashboard({ onDetect, onHistory }: { onDetect: () => void; onHistory: () => void }) {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(false)
  const [retry, setRetry] = useState(0)
  useEffect(() => {
    let active = true
    setLoading(true); setError(false)
    getDashboardStats().then(({ data }) => { if (active) setStats(data) }).catch(() => { if (active) setError(true) }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [retry])

  const metrics = [
    { label: 'Total analyses', value: stats?.total_analyses, icon: FileImage, tint: 'green', note: 'Saved diagnoses' },
    { label: 'Healthy plants', value: stats?.healthy_count, icon: ShieldCheck, tint: 'mint', note: 'Healthy predictions' },
    { label: 'Diseased plants', value: stats?.diseased_count, icon: Activity, tint: 'amber', note: 'Diseased predictions' },
    { label: 'Inconclusive', value: stats?.inconclusive_count, icon: CircleHelp, tint: 'slate', note: 'Below confidence threshold' },
    { label: 'Most detected', value: stats?.most_frequent_disease?.name, icon: Leaf, tint: 'green', note: stats?.most_frequent_disease ? `${stats.most_frequent_disease.count} detections` : 'No disease records' },
  ]
  const hasRecords = Boolean(stats?.total_analyses)
  return <>
    <div className="welcome-banner"><div className="banner-copy"><span className="banner-kicker"><Leaf size={14} /> YOUR PLANT HEALTH OVERVIEW</span><h2>Small steps make<br />healthier harvests.</h2><p>Start by checking a leaf. Your analysis history and insights will grow here over time.</p><button className="banner-button" onClick={onDetect}>Analyze a leaf <ArrowRight size={16} /></button></div><div className="banner-art" aria-hidden="true"><div className="sun-orb" /><div className="art-leaf leaf-one"><Leaf size={65} /></div><div className="art-leaf leaf-two"><Leaf size={48} /></div><div className="art-stem" /><div className="art-ground" /></div></div>
    {error && <div className="inline-state error-state"><span>Could not load dashboard data.</span><button className="text-button" onClick={() => setRetry(value => value + 1)}>Try again <ArrowRight size={13} /></button></div>}
    <div className="metric-grid">{metrics.map(({ label, value, icon: Icon, tint, note }) => <article className="metric-card" key={label}><div className={`metric-icon ${tint}`}><Icon size={17} /></div><span className="metric-label">{label}</span><strong className="metric-value">{loading ? '…' : value ?? '—'}</strong><small>{loading ? 'Loading database totals…' : note}</small></article>)}</div>
    <div className="dashboard-grid"><section className="panel activity-panel"><div className="panel-heading"><div><h3>Diagnosis activity</h3><p>Daily analyses over the last week</p></div><button className="text-button" onClick={onHistory}>View history <ArrowRight size={14} /></button></div>{loading ? <div className="chart-loading">Loading activity…</div> : error || !hasRecords ? <ChartEmpty text={error ? 'Activity unavailable' : 'No activity yet'} /> : <div className="chart-wrap activity-chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={stats?.diagnosis_activity} margin={{ top: 12, right: 12, left: -18, bottom: 0 }}><defs><linearGradient id="activityFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#7da57b" stopOpacity={0.25} /><stop offset="95%" stopColor="#7da57b" stopOpacity={0.02} /></linearGradient></defs><CartesianGrid stroke="#edf0eb" strokeDasharray="3 4" vertical={false} /><XAxis dataKey="date" tickFormatter={value => value.slice(5)} tickLine={false} axisLine={false} tick={{ fontSize: 9, fill: '#929c92' }} /><YAxis allowDecimals={false} tickLine={false} axisLine={false} tick={{ fontSize: 9, fill: '#929c92' }} /><Tooltip /><Area type="monotone" dataKey="count" name="Analyses" stroke="#5b8b63" strokeWidth={2} fill="url(#activityFill)" /></AreaChart></ResponsiveContainer></div>}</section><section className="panel quick-panel"><div className="panel-heading"><div><h3>Quick actions</h3><p>Keep your plants in good shape</p></div></div><button className="quick-action" onClick={onDetect}><span className="quick-icon green"><ScanIcon /></span><span><b>Check a plant</b><small>Upload a leaf photo for analysis</small></span><ArrowRight size={16} /></button><button className="quick-action" onClick={onHistory}><span className="quick-icon tan"><Clock3 size={18} /></span><span><b>Browse history</b><small>Review your past analyses</small></span><ArrowRight size={16} /></button><div className="model-note"><span className="note-check"><Check size={13} /></span><span>Insights are calculated from saved diagnoses.</span></div></section></div>
    <div className="insight-grid"><ChartPanel title="Health distribution" subtitle="Prediction status"><DistributionChart data={stats?.health_distribution || []} loading={loading} hasRecords={hasRecords} /></ChartPanel><ChartPanel title="Disease frequency" subtitle="Most common detected diseases"><SimpleBarChart data={stats?.disease_frequency || []} loading={loading} hasRecords={hasRecords} /></ChartPanel><ChartPanel title="Plant species" subtitle="Analyses by plant"><SimpleBarChart data={stats?.plant_distribution || []} loading={loading} hasRecords={hasRecords} /></ChartPanel></div>
    <section className="panel recent-panel"><div className="panel-heading"><div><h3>Recent diagnoses</h3><p>The latest records saved in your workspace</p></div><button className="text-button" onClick={onHistory}>See all <ArrowRight size={14} /></button></div>{loading ? <div className="chart-loading">Loading recent diagnoses…</div> : !stats?.recent_diagnoses.length ? <ChartEmpty text={error ? 'Recent records unavailable' : 'No diagnoses to show'} /> : <div className="recent-list">{stats.recent_diagnoses.map(record => <button className="recent-row" key={record.id} onClick={onHistory}><img src={record.image_url} alt="" /><span className="recent-main"><b>{record.plant_species}</b><small>{record.predicted_disease}</small></span><span className={`status-chip ${record.health_status.toLowerCase()}`}>{record.health_status}</span><span className="recent-date">{new Date(record.created_at).toLocaleDateString()}</span><ArrowRight size={14} /></button>)}</div>}</section>
  </>
}

function ChartPanel({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) { return <section className="panel insight-panel"><div className="panel-heading"><div><h3>{title}</h3><p>{subtitle}</p></div></div>{children}</section> }
function DistributionChart({ data, loading, hasRecords }: { data: { name: string; count: number }[]; loading: boolean; hasRecords: boolean }) { if (loading) return <div className="chart-loading">Loading…</div>; if (!hasRecords) return <ChartEmpty />; return <div className="donut-wrap"><ResponsiveContainer width="54%" height={155}><PieChart><Pie data={data} dataKey="count" nameKey="name" innerRadius={42} outerRadius={62} paddingAngle={2}>{data.map((item, i) => <Cell key={item.name} fill={CHART_COLORS[i % CHART_COLORS.length]} />)}</Pie><Tooltip /></PieChart></ResponsiveContainer><div className="legend-list">{data.map((item, i) => <span key={item.name}><i style={{ background: CHART_COLORS[i % CHART_COLORS.length] }} />{item.name}<b>{item.count}</b></span>)}</div></div> }
function SimpleBarChart({ data, loading, hasRecords }: { data: { name: string; count: number }[]; loading: boolean; hasRecords: boolean }) { if (loading) return <div className="chart-loading">Loading…</div>; if (!hasRecords || !data.length) return <ChartEmpty />; return <div className="mini-bar-chart"><ResponsiveContainer width="100%" height={165}><BarChart data={data} layout="vertical" margin={{ top: 2, right: 10, left: 5, bottom: 0 }}><CartesianGrid stroke="#edf0eb" horizontal={false} /><XAxis type="number" allowDecimals={false} hide /><YAxis type="category" dataKey="name" width={93} tickLine={false} axisLine={false} tick={{ fontSize: 8, fill: '#78847a' }} /><Tooltip /><Bar dataKey="count" name="Analyses" fill="#739771" radius={[0, 4, 4, 0]} barSize={12} /></BarChart></ResponsiveContainer></div> }

function Detect({ modelAvailable }: { modelAvailable: boolean }) {
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState('')
  const [error, setError] = useState('')
  const [result, setResult] = useState<PredictionResponse | null>(null)
  const [analyzing, setAnalyzing] = useState(false)
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const chooseFile = (next?: File) => {
    setError('')
    if (!next) return
    if (!['image/jpeg', 'image/png'].includes(next.type)) { setError('Choose a JPG, JPEG, or PNG image.'); return }
    if (next.size > 10 * 1024 * 1024) { setError('This image is larger than 10 MB. Choose a smaller file.'); return }
    if (preview) URL.revokeObjectURL(preview)
    setResult(null); setFile(next); setPreview(URL.createObjectURL(next))
  }
  const clear = () => { if (preview) URL.revokeObjectURL(preview); setFile(null); setPreview(''); setResult(null); setError(''); if (inputRef.current) inputRef.current.value = '' }
  const analyze = async () => {
    if (!file || !modelAvailable || analyzing) return
    setAnalyzing(true); setError('')
    try {
      const response = await predictImage(file)
      setResult(response.data)
    } catch (cause) {
      const detail = axios.isAxiosError(cause) ? cause.response?.data?.detail : undefined
      setError(typeof detail === 'string' ? detail : 'Could not connect to the analysis service. Check that the backend is running and try again.')
    } finally { setAnalyzing(false) }
  }
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview) }, [preview])
  return <><div className="detect-layout"><section className="panel upload-panel"><div className="panel-heading"><div><h3>Upload a leaf image</h3><p>Use a clear photo of a single leaf for best results.</p></div><span className="step-chip">STEP 01</span></div><input ref={inputRef} type="file" accept="image/jpeg,image/png" hidden onChange={e => chooseFile(e.target.files?.[0])} />{preview ? <div className="preview-box"><img src={preview} alt="Selected leaf preview" /><button className="remove-image" onClick={clear} aria-label="Remove selected image"><X size={17} /></button><div className="preview-caption"><FileImage size={15} /><span>{file?.name}</span><small>{file ? `${(file.size / 1024 / 1024).toFixed(2)} MB` : ''}</small></div></div> : <button className={`dropzone ${dragging ? 'dragging' : ''}`} onClick={() => inputRef.current?.click()} onDragOver={e => { e.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)} onDrop={e => { e.preventDefault(); setDragging(false); chooseFile(e.dataTransfer.files[0]) }}><span className="upload-icon"><CloudUpload size={25} /></span><b>Drop your leaf image here</b><span>or <em>browse files</em> from your device</span><small>JPG or PNG <i>·</i> Up to 10 MB</small></button>}{error && <p className="inline-error"><X size={14} />{error}</p>}<div className="upload-actions"><div className="privacy-note"><ShieldCheck size={16} /><span>Your image stays in your local workspace.</span></div>{file && <button className="outline-button" onClick={() => inputRef.current?.click()}>Replace image</button>}</div></section><aside className="panel analysis-panel"><span className="analysis-illustration"><Leaf size={25} /></span><h3>{analyzing ? 'Analyzing image…' : result ? 'Analysis complete' : 'Ready when you are'}</h3><p>{result ? 'Your result was saved to diagnosis history.' : 'Select a clear image of a leaf to prepare your analysis.'}</p><div className="analysis-divider" /><div className="analysis-step"><span>1</span><p><b>Upload a leaf photo</b><small>Use JPG or PNG, under 10 MB</small></p></div><div className="analysis-step"><span>2</span><p><b>Run an AI check</b><small>{modelAvailable ? 'Model ready for analysis' : 'Prediction available after model setup'}</small></p></div><button className="primary-button analyze-button" disabled={!file || !modelAvailable || analyzing} onClick={analyze}><ScanIcon size={16} /> {analyzing ? 'Analyzing…' : 'Analyze image'}</button>{!modelAvailable && <div className="model-unavailable"><span /> Real model not configured yet</div>}</aside></div>{result && <PredictionResult result={result} />}</>
}

function PredictionResult({ result }: { result: PredictionResponse }) {
  const badgeClass = result.health_status.toLowerCase()
  return <section className="panel prediction-result"><div className="result-heading"><span className="result-check"><Check size={18} /></span><div><small>ANALYSIS RESULT</small><h3>{result.health_status === 'Inconclusive' ? 'More information is needed' : result.health_status === 'Healthy' ? 'Plant appears healthy' : 'Potential disease detected'}</h3></div><span className={`result-badge ${badgeClass}`}>{result.health_status}</span></div><div className="result-main"><div><span className="result-label">PLANT</span><b>{result.plant_species}</b></div><div><span className="result-label">PREDICTION</span><b>{result.predicted_disease}</b></div><div><span className="result-label">MODEL CONFIDENCE</span><b>{(result.confidence * 100).toFixed(1)}%</b></div></div><div className="top-predictions"><div className="top-predictions-title"><b>Top predictions</b><small>Model version {result.model_version}</small></div>{result.top_predictions.map(item => <div className="prediction-row" key={item.class_name}><span>{item.class_name}</span><div className="probability-track"><i style={{ width: `${Math.max(0, Math.min(100, item.probability * 100))}%` }} /></div><b>{(item.probability * 100).toFixed(1)}%</b></div>)}</div><p className="confidence-disclaimer"><ShieldCheck size={15} /> Model confidence is not the same as clinical certainty. Confirm uncertain or serious symptoms with a qualified agricultural professional.</p></section>
}

function History() {
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [sort, setSort] = useState<'newest' | 'oldest'>('newest')
  const [page, setPage] = useState(1)
  const [data, setData] = useState<{ items: DiagnosisRecord[]; total: number; pages: number } | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const [selected, setSelected] = useState<DiagnosisRecord | null>(null)
  const [deleting, setDeleting] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [reporting, setReporting] = useState(false)
  useEffect(() => {
    let active = true
    const timer = window.setTimeout(() => {
      setLoading(true); setError('')
      getHistory({ search: search || undefined, health_status: status || undefined, date_from: dateFrom || undefined, date_to: dateTo || undefined, sort, page, page_size: 10 })
        .then(({ data: result }) => { if (active) { setData(result); if (result.pages && page > result.pages) setPage(result.pages) } })
        .catch(() => { if (active) setError('Could not load diagnosis history. Check the backend connection and try again.') })
        .finally(() => { if (active) setLoading(false) })
    }, search ? 250 : 0)
    return () => { active = false; window.clearTimeout(timer) }
  }, [search, status, dateFrom, dateTo, sort, page, reload])
  const openRecord = async (record: DiagnosisRecord) => {
    try { const { data: detail } = await getHistoryRecord(record.id); setSelected(detail) }
    catch { setError('Could not open that diagnosis record.') }
  }
  const removeRecord = async (id: number) => {
    if (!window.confirm('Delete this diagnosis and its uploaded image?')) return
    setDeleting(true)
    try { await deleteHistoryRecord(id); setSelected(null); setReload(value => value + 1) }
    catch { setError('This diagnosis could not be deleted. Please try again.') }
    finally { setDeleting(false) }
  }
  const clearAll = async () => {
    if (!window.confirm('Delete all diagnosis records in this workspace and their uploaded images? This cannot be undone.')) return
    setDeleting(true)
    try { await clearHistory(); setSelected(null); setPage(1); setReload(value => value + 1) }
    catch { setError('Diagnosis history could not be cleared. Please try again.') }
    finally { setDeleting(false) }
  }
  const clearFilters = () => { setSearch(''); setStatus(''); setDateFrom(''); setDateTo(''); setPage(1) }
  const saveDownload = (blob: Blob, filename: string) => { const url = URL.createObjectURL(blob); const link = document.createElement('a'); link.href = url; link.download = filename; link.click(); window.setTimeout(() => URL.revokeObjectURL(url), 1000) }
  const exportCsv = async () => { setExporting(true); setError(''); try { const { data: blob } = await downloadHistoryCsv({ search: search || undefined, health_status: status || undefined, date_from: dateFrom || undefined, date_to: dateTo || undefined, sort }); saveDownload(blob, 'agriscan-history.csv') } catch { setError('CSV export failed. Please try again.') } finally { setExporting(false) } }
  const exportReport = async () => { if (!selected) return; setReporting(true); setError(''); try { const { data: blob } = await downloadReport(selected.id); saveDownload(blob, `agriscan-diagnosis-${selected.id}.pdf`) } catch { setError('PDF report could not be created. Please try again.') } finally { setReporting(false) } }
  return <>
    <div className="toolbar panel history-toolbar"><label className="search-box"><Search size={17} /><input value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} placeholder="Search plants or diseases…" /></label><label className="filter-select"><Filter size={15} /><select aria-label="Filter by status" value={status} onChange={e => { setStatus(e.target.value); setPage(1) }}><option value="">All statuses</option><option>Healthy</option><option>Diseased</option><option>Inconclusive</option></select><ChevronDown size={13} /></label><label className="date-filter"><span>From</span><input type="date" value={dateFrom} onChange={e => { setDateFrom(e.target.value); setPage(1) }} /></label><label className="date-filter"><span>To</span><input type="date" value={dateTo} onChange={e => { setDateTo(e.target.value); setPage(1) }} /></label><button className="outline-button" disabled={exporting} onClick={exportCsv}><Download size={14} /> {exporting ? 'Exporting…' : 'Export CSV'}</button><button className="sort-button" onClick={() => setSort(value => value === 'newest' ? 'oldest' : 'newest')}><ArrowDownUp size={15} /> {sort === 'newest' ? 'Newest first' : 'Oldest first'}</button>{data?.total ? <button className="danger-button" disabled={deleting} onClick={clearAll}><Trash2 size={14} /> Clear all</button> : null}</div>
    {error && <div className="inline-state error-state"><span>{error}</span><button className="text-button" onClick={() => setReload(value => value + 1)}>Retry <ArrowRight size={13} /></button></div>}
    <section className="panel history-table-panel">{loading ? <div className="state-panel"><span className="spinner" /> Loading diagnoses…</div> : data?.items.length ? <><div className="history-table-head"><span>PLANT / DISEASE</span><span>STATUS</span><span>CONFIDENCE</span><span>DATE</span><span /></div><div className="history-rows">{data.items.map(record => <div className="history-row" key={record.id}><button className="history-record-open" onClick={() => openRecord(record)}><img src={record.image_url} alt="" /><span className="history-record-main"><b>{record.plant_species}</b><small>{record.predicted_disease}</small></span></button><span className={`status-chip ${record.health_status.toLowerCase()}`}>{record.health_status}</span><span className="history-confidence">{(record.confidence * 100).toFixed(1)}%</span><span className="history-date">{new Date(record.created_at).toLocaleString()}</span><button className="row-delete" disabled={deleting} aria-label={`Delete diagnosis ${record.id}`} onClick={() => removeRecord(record.id)}><Trash2 size={15} /></button></div>)}</div><div className="pagination"><span>{data.total} diagnosis{data.total === 1 ? '' : 'es'}</span><div><button className="outline-button" disabled={page <= 1} onClick={() => setPage(value => value - 1)}>Previous</button><span>Page {page} of {Math.max(data.pages, 1)}</span><button className="outline-button" disabled={page >= data.pages} onClick={() => setPage(value => value + 1)}>Next</button></div></div></> : <div className="state-panel empty-history"><span className="empty-circle"><Clock3 size={23} /></span><h3>{error ? 'History unavailable' : search || status || dateFrom || dateTo ? 'No matching diagnoses' : 'Your history is clear'}</h3><p>{search || status || dateFrom || dateTo ? 'Try changing or clearing your search and filters.' : 'Analyses you complete will appear here with their images and results.'}</p>{(search || status || dateFrom || dateTo) && <button className="text-button" onClick={clearFilters}>Clear filters <X size={14} /></button>}</div>}</section>
    {selected && <div className="modal-backdrop" onClick={() => setSelected(null)}><section className="panel detail-modal" role="dialog" aria-modal="true" aria-label="Diagnosis details" onClick={event => event.stopPropagation()}><div className="modal-header"><div><small>DIAGNOSIS #{selected.id}</small><h2>Diagnosis details</h2></div><button className="icon-button" onClick={() => setSelected(null)} aria-label="Close details"><X size={18} /></button></div><img className="detail-image" src={selected.image_url} alt={`Uploaded leaf for ${selected.plant_species}`} /><div className="detail-fields"><span><small>PLANT</small><b>{selected.plant_species}</b></span><span><small>PREDICTION</small><b>{selected.predicted_disease}</b></span><span><small>HEALTH STATUS</small><b>{selected.health_status}</b></span><span><small>MODEL CONFIDENCE</small><b>{(selected.confidence * 100).toFixed(1)}%</b></span></div><p className="detail-time">{new Date(selected.created_at).toLocaleString()} <span>·</span> {selected.model_version}</p><div className="top-predictions">{selected.top_predictions.map(item => <div className="prediction-row" key={item.class_name}><span>{item.class_name}</span><div className="probability-track"><i style={{ width: `${item.probability * 100}%` }} /></div><b>{(item.probability * 100).toFixed(1)}%</b></div>)}</div><button className="outline-button modal-delete" disabled={reporting} onClick={exportReport}><Download size={14} /> {reporting ? 'Creating PDF…' : 'Download PDF report'}</button><button className="danger-button modal-delete" disabled={deleting} onClick={() => removeRecord(selected.id)}><Trash2 size={14} /> Delete diagnosis</button></section></div>}
  </>
}

function Library() {
  const [search, setSearch] = useState('')
  const [plant, setPlant] = useState('')
  const [category, setCategory] = useState('')
  const [entries, setEntries] = useState<DiseaseEntry[]>([])
  const [plants, setPlants] = useState<string[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState<DiseaseEntry | null>(null)
  const [retry, setRetry] = useState(0)
  useEffect(() => {
    let active = true
    const timer = window.setTimeout(() => {
      setLoading(true); setError('')
      getDiseases({ search: search || undefined, plant: plant || undefined, category: category || undefined, page: 1, page_size: 100 })
        .then(({ data }) => { if (active) { setEntries(data.items); setPlants(data.plants) } })
        .catch(() => { if (active) setError('Could not load the disease library. Check that the backend is running.') })
        .finally(() => { if (active) setLoading(false) })
    }, search ? 250 : 0)
    return () => { active = false; window.clearTimeout(timer) }
  }, [search, plant, category, retry])
  const categories = Array.from(new Set(entries.map(entry => entry.category))).sort()
  const openDisease = async (entry: DiseaseEntry) => {
    setSelected(entry); setError('')
    try { const { data: detail } = await getDisease(entry.id); setSelected(detail) }
    catch { setError('Could not open this disease guide.') }
  }
  return <>
    <div className="library-tools panel"><label className="search-box"><Search size={17} /><input placeholder="Search diseases, plants, or symptoms…" value={search} onChange={e => setSearch(e.target.value)} /></label><label className="select-wrap"><Sprout size={16} /><select aria-label="Filter by plant" value={plant} onChange={e => setPlant(e.target.value)}><option value="">All plants</option>{plants.map(value => <option key={value}>{value}</option>)}</select><ChevronDown size={14} /></label><label className="select-wrap"><Filter size={15} /><select aria-label="Filter by category" value={category} onChange={e => setCategory(e.target.value)}><option value="">All categories</option>{categories.map(value => <option key={value}>{value}</option>)}</select><ChevronDown size={14} /></label></div>
    {error && <div className="inline-state error-state"><span>{error}</span><button className="text-button" onClick={() => setRetry(value => value + 1)}>Try again <ArrowRight size={13} /></button></div>}
    {loading ? <section className="panel state-panel"><span className="spinner" /> Loading disease guides…</section> : entries.length ? <><div className="library-count">{entries.length} guide{entries.length === 1 ? '' : 's'} <span>PlantVillage class information · informational guidance</span></div><div className="disease-grid">{entries.map(entry => <button className="panel disease-card" key={entry.id} onClick={() => openDisease(entry)}><div className="disease-card-top"><span className="disease-icon"><Leaf size={18} /></span><span className="category-chip">{entry.category}</span></div><span className="disease-card-plant">{entry.plant_species}</span><b>{entry.disease_name}</b><p>{entry.description}</p><span className="disease-card-link">View guide <ArrowRight size={13} /></span></button>)}</div></> : <section className="panel library-empty"><span className="library-illustration"><BookOpen size={25} /></span><h3>{error ? 'Library unavailable' : search || plant || category ? 'No guides match those filters' : 'No disease guides found'}</h3><p>{search || plant || category ? 'Try changing or clearing your search and filters.' : 'Disease information will appear here after the database is initialized.'}</p>{(search || plant || category) && <button className="text-button" onClick={() => { setSearch(''); setPlant(''); setCategory('') }}>Clear filters <X size={14} /></button>}<small>Guidance is informational and not a substitute for professional agricultural diagnosis.</small></section>}
    {selected && <div className="modal-backdrop" onClick={() => setSelected(null)}><section className="panel disease-modal" role="dialog" aria-modal="true" aria-label={`${selected.disease_name} guide`} onClick={event => event.stopPropagation()}><div className="modal-header"><div><small>{selected.plant_species.toUpperCase()} · {selected.category.toUpperCase()}</small><h2>{selected.disease_name}</h2></div><button className="icon-button" onClick={() => setSelected(null)} aria-label="Close guide"><X size={18} /></button></div><p className="disease-description">{selected.description}</p><GuideSection title="Common symptoms" text={selected.symptoms} /><GuideSection title="Possible causes" text={selected.causes} /><GuideSection title="Prevention" text={selected.prevention} /><GuideSection title="Management" text={selected.management} />{selected.reference_url && <a className="source-link" href={selected.reference_url} target="_blank" rel="noreferrer">Read the extension reference <ArrowRight size={14} /></a>}<p className="guide-disclaimer">This guide is educational. Symptoms can overlap; seek a local agricultural professional for confirmation and crop-specific decisions.</p></section></div>}
  </>
}

function GuideSection({ title, text }: { title: string; text: string }) { return <div className="guide-section"><h3>{title}</h3><p>{text}</p></div> }

function Analytics() {
  const [data, setData] = useState<AnalyticsData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(false)
  const [period, setPeriod] = useState<'weekly' | 'monthly'>('weekly')
  const [retry, setRetry] = useState(0)
  useEffect(() => { setLoading(true); setError(false); getAnalytics().then(({ data: result }) => setData(result)).catch(() => setError(true)).finally(() => setLoading(false)) }, [retry])
  const hasRecords = Boolean(data?.total_analyses)
  const trend = period === 'weekly' ? data?.weekly_trend.map(item => ({ label: item.week_start, count: item.count })) : data?.monthly_trend.map(item => ({ label: item.month, count: item.count }))
  return <>
    {error && <div className="inline-state error-state"><span>Could not load analytics from the database.</span><button className="text-button" onClick={() => setRetry(value => value + 1)}>Try again <ArrowRight size={13} /></button></div>}
    <div className="analytics-summary"><article className="panel summary-card"><span className="metric-icon green"><FileImage size={17} /></span><span>Total analyses</span><b>{loading ? '…' : data?.total_analyses ?? '—'}</b></article><article className="panel summary-card"><span className="metric-icon mint"><ShieldCheck size={17} /></span><span>Healthy / diseased ratio</span><b>{loading ? '…' : data?.healthy_to_diseased_ratio == null ? '—' : `${data.healthy_to_diseased_ratio.toFixed(2)} : 1`}</b></article><article className="panel summary-card"><span className="metric-icon amber"><Activity size={17} /></span><span>Diseased predictions</span><b>{loading ? '…' : data ? data.health_distribution.find(item => item.name === 'Diseased')?.count ?? 0 : '—'}</b></article></div>
    <div className="analytics-grid"><ChartPanel title="Diagnosis trend" subtitle={period === 'weekly' ? 'By week, last 8 weeks' : 'By month, last 12 months'}><div className="chart-control"><button className={period === 'weekly' ? 'selected' : ''} onClick={() => setPeriod('weekly')}>Weekly</button><button className={period === 'monthly' ? 'selected' : ''} onClick={() => setPeriod('monthly')}>Monthly</button></div>{loading ? <div className="chart-loading">Loading trend…</div> : !hasRecords ? <ChartEmpty /> : <div className="analytics-chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={trend} margin={{ top: 12, right: 12, left: -18, bottom: 0 }}><CartesianGrid stroke="#edf0eb" strokeDasharray="3 4" vertical={false} /><XAxis dataKey="label" tickFormatter={value => period === 'weekly' ? value.slice(5) : value.slice(2)} tickLine={false} axisLine={false} tick={{ fontSize: 9, fill: '#929c92' }} /><YAxis allowDecimals={false} tickLine={false} axisLine={false} tick={{ fontSize: 9, fill: '#929c92' }} /><Tooltip /><Area type="monotone" dataKey="count" name="Diagnoses" stroke="#5b8b63" strokeWidth={2} fill="#e5efe2" /></AreaChart></ResponsiveContainer></div>}</ChartPanel><ChartPanel title="Healthy vs. diseased" subtitle="Status of saved predictions"><DistributionChart data={data?.health_distribution || []} loading={loading} hasRecords={hasRecords} /></ChartPanel><ChartPanel title="Disease frequency" subtitle="Diseased predictions"><SimpleBarChart data={data?.disease_frequency || []} loading={loading} hasRecords={hasRecords} /></ChartPanel><ChartPanel title="Plant species" subtitle="Diagnoses by plant"><SimpleBarChart data={data?.plant_distribution || []} loading={loading} hasRecords={hasRecords} /></ChartPanel><ChartPanel title="Plant-wise disease distribution" subtitle="Most recorded plant and disease pairs">{loading ? <div className="chart-loading">Loading distribution…</div> : !data?.plant_disease_distribution.length ? <ChartEmpty /> : <div className="distribution-table"><div className="distribution-table-head"><span>Plant</span><span>Disease</span><span>Count</span></div>{data.plant_disease_distribution.slice(0, 12).map(item => <div key={`${item.plant_species}:${item.disease}`}><span>{item.plant_species}</span><span>{item.disease}</span><b>{item.count}</b></div>)}</div>}</ChartPanel></div>
  </>
}

function SettingsPage({ health, connectionError }: { health: HealthResponse | null; connectionError: boolean }) { return <div className="settings-stack"><section className="panel settings-section"><div className="settings-title"><span className="settings-symbol"><Grid2X2 size={18} /></span><div><h3>Workspace</h3><p>General details for your AgriScan space.</p></div></div><div className="settings-row"><div><b>Workspace name</b><small>This is the name shown in your sidebar.</small></div><span className="settings-value">Greenhouse</span></div><div className="settings-row"><div><b>Language</b><small>Display language for the interface.</small></div><span className="settings-value">English <ChevronDown size={14} /></span></div></section><section className="panel settings-section"><div className="settings-title"><span className="settings-symbol sage"><Activity size={18} /></span><div><h3>Analysis & privacy</h3><p>How AgriScan handles plant images and results.</p></div></div><div className="settings-row"><div><b>Image storage</b><small>Uploaded images are stored with diagnosis records.</small></div><span className="settings-value">Local workspace</span></div><div className="settings-row"><div><b>Inference model</b><small>Model availability is reported by the backend.</small></div><span className={`connection-badge ${connectionError ? 'warning' : ''}`}><i />{connectionError ? 'API offline' : health?.model_available ? 'Ready' : 'Not configured'}</span></div></section><div className="settings-help"><CircleHelp size={17} /><span><b>Need help?</b> AgriScan AI is in active development. Model setup and diagnosis features are coming in a later phase.</span></div></div> }
