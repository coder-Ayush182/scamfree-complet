import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Activity, ArrowRight, BarChart3, ChevronDown, CircleAlert, Clock3, Crosshair, ListFilter, Radar, ScanLine, ShieldAlert, ShieldCheck } from 'lucide-react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { getDashboardStats, getMonthlyTrend, getRecentScans } from '@/utils/api'
import type { DashboardStats, MonthlyTrend, RecentScan } from '@/utils/api'
import { useAuthStore, useScanStore } from '@/store/useStore'
import { scanners } from '@/components/Layout'
import { RiskBadge } from '@/components/ui/ResultCard'
import AnimatedNumber from '@/components/ui/AnimatedNumber'
import { spring } from '@/components/ui/motion'

type Data = { stats: DashboardStats | null; trend: MonthlyTrend[]; recent: RecentScan[] }
const emptyData: Data = { stats: null, trend: [], recent: [] }
const typeLabel = (type: string) => scanners.find(item => item.to === '/' + type)?.short ?? type
const tooltip = { background: '#101c30', border: '1px solid #2a3b53', borderRadius: '9px', color: '#edf5ff', fontSize: 13 }
const month = (value: string) => {
  const date = new Date(value + '-01T00:00:00Z')
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString(undefined, { month: 'short', timeZone: 'UTC' })
}

export default function DashboardPage() {
  const token = useAuthStore(state => state.token)
  const [data, setData] = useState<Data>(emptyData)
  const [fetching, setFetching] = useState(!!token)
  const [error, setError] = useState('')
  const [revision, setRevision] = useState(0)
  const [expanded, setExpanded] = useState<number | null>(null)
  const local = useScanStore(state => state.history)
  const reduced = useReducedMotion()
  useEffect(() => {
    if (!token) { setData(emptyData); setFetching(false); setError(''); return }
    let active = true
    let pending = false
    async function refresh(initial = false) {
      if (pending) return
      pending = true
      if (initial) setFetching(true)
      try {
        const [stats, trend, recent] = await Promise.all([getDashboardStats(), getMonthlyTrend(), getRecentScans()])
        if (active) { setData({ stats, trend, recent }); setError('') }
      } catch {
        if (active) setError('Dashboard data could not be refreshed.')
      } finally {
        pending = false
        if (active) setFetching(false)
      }
    }
    void refresh(true)
    const timer = window.setInterval(() => { if (!document.hidden) void refresh() }, 30000)
    return () => { active = false; window.clearInterval(timer) }
  }, [token, revision])

  const { stats, trend, recent } = token ? data : emptyData
  const kpis = [
    { label: 'Total scans', icon: ScanLine, value: stats?.total_scans, theme: 'cyan', detail: 'Across all scan types' },
    { label: 'Threats flagged', icon: ShieldAlert, value: stats?.scam_count, theme: 'amber', detail: 'Medium risk and above' },
    { label: 'Critical alerts', icon: CircleAlert, value: stats ? recent.filter(scan => scan.risk_label === 'critical').length : undefined, theme: 'crimson', detail: 'Among the last 20 scans' },
    { label: 'Safe rate', icon: ShieldCheck, value: stats ? (stats.total_scans ? Math.round(stats.safe_count / stats.total_scans * 1000) / 10 : 0) : undefined, theme: 'emerald', detail: 'Safe or low risk', suffix: '%' },
  ]
  const breakdown = Object.entries(stats?.by_type ?? {}).map(([key, count]) => ({ name: typeLabel(key), count }))
    .sort((a, b) => b.count - a.count)
  const empty = fetching ? 'Loading scan activity…' : token ? 'Your scans will appear here.' : 'Sign in to see your scan activity.'

  return <div className="dashboard">
    <section className="overview-hero">
      <div className="overview-copy">
        <div className="eyebrow mono"><span /> THREAT INTELLIGENCE</div>
        <h1>Defense <span>Overview</span></h1>
        <p>Check suspicious messages, links, and payments. Follow your scan activity from one workspace.</p>
        <div className="hero-actions"><Link to="/message" className="primary-button"><ScanLine size={17} /> New scan <ArrowRight size={16} /></Link>
          <Link to={token ? '/assistant' : '/login'} className="secondary-button">{token ? 'Ask AI Assistant' : 'Sign in'} <ArrowRight size={15} /></Link></div>
      </div>
      <div className="hero-art" aria-hidden="true">
        <div className="radar-grid" /><div className="radar-ring radar-ring-outer" /><div className="radar-ring radar-ring-middle" /><div className="radar-ring radar-ring-inner" /><div className="radar-cross" />
        <div className="radar-sweep" /><span className="radar-node node-one" /><span className="radar-node node-two" /><span className="radar-node node-three" />
        <div className="radar-core"><ShieldCheck size={58} strokeWidth={1.25} /></div>
      </div>
    </section>
    {error && <div className="form-error dashboard-error" role="alert"><CircleAlert size={17} />{error}<button type="button" className="text-button" onClick={() => setRevision(previous => previous + 1)}>Retry</button></div>}
    <section aria-labelledby="kpi-title">
      <div className="section-title"><h2 id="kpi-title">Security summary</h2><span className="mono"><Activity size={14} /> {token ? 'ACCOUNT ACTIVITY' : 'GUEST VIEW'}</span></div>
      <div className="kpi-grid">
        {kpis.map(({ label, icon: Icon, value, theme, detail, suffix }, index) => <motion.article key={label} className={'surface kpi ' + theme}
          initial={{ opacity: 0, y: 9 }} animate={{ opacity: 1, y: 0 }} transition={{ ...spring, delay: reduced ? 0 : index * 0.05 }}>
          <div><span>{label}</span><span className="kpi-icon"><Icon size={17} /></span></div>
          <strong>{value === undefined ? '—' : <AnimatedNumber value={value} suffix={suffix} />}</strong><small>{detail}</small>
        </motion.article>)}
      </div>
    </section>
    <div className="analytics-grid">
      <section className="surface chart-card">
        <div className="card-heading"><span className="small-icon"><Activity size={17} /></span><div><h2>Scan activity</h2><p>Monthly risk breakdown</p></div></div>
        <div className="chart-legend"><span><i /> Safe / low</span><span><i /> Flagged</span></div>
        {trend.length ? <div className="chart" role="img" aria-label="Monthly safe and flagged scan trend">
          <ResponsiveContainer width="100%" height="100%"><AreaChart data={trend} margin={{ left: -22, right: 10, top: 10 }}>
            <defs><linearGradient id="safe-area" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#10b981" stopOpacity={0.38} /><stop offset="100%" stopColor="#10b981" stopOpacity={0} /></linearGradient><linearGradient id="threat-area" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#f59e0b" stopOpacity={0.3} /><stop offset="100%" stopColor="#f59e0b" stopOpacity={0} /></linearGradient></defs>
            <CartesianGrid stroke="#25334a" vertical={false} strokeDasharray="3 4" /><XAxis dataKey="month" tickFormatter={month} tick={{ fill: '#a0b4cc', fontSize: 11 }} axisLine={false} tickLine={false} /><YAxis allowDecimals={false} tick={{ fill: '#a0b4cc', fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={tooltip} labelStyle={{ color: '#edf5ff' }} labelFormatter={month} />
            <Area dataKey="safe_count" name="Safe / low" type="monotone" fill="url(#safe-area)" stroke="#34d399" strokeWidth={2} dot={{ r: 2 }} isAnimationActive={!reduced} />
            <Area dataKey="scam_count" name="Flagged" type="monotone" fill="url(#threat-area)" stroke="#fbbf24" strokeWidth={2} dot={{ r: 2 }} isAnimationActive={!reduced} />
          </AreaChart></ResponsiveContainer>
        </div> : <div className="chart-empty"><Activity size={23} /><span>{empty}</span></div>}
      </section>
      <section className="surface chart-card">
        <div className="card-heading"><span className="small-icon"><BarChart3 size={17} /></span><div><h2>Scan categories</h2><p>{stats?.most_common_scam_type ? 'Most flagged · ' + typeLabel(stats.most_common_scam_type) : 'Volume by detection tool'}</p></div></div>
        {breakdown.length ? <div className="chart category-chart" role="img" aria-label="Total scans by detection tool">
          <ResponsiveContainer width="100%" height="100%"><BarChart data={breakdown} layout="vertical" margin={{ left: 0, right: 16 }}>
            <XAxis type="number" hide allowDecimals={false} /><YAxis type="category" dataKey="name" width={86} tick={{ fill: '#a0b4cc', fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={tooltip} labelStyle={{ color: '#edf5ff' }} cursor={{ fill: '#ffffff09' }} />
            <Bar dataKey="count" name="Scans" fill="#22d3ee" radius={[0, 5, 5, 0]} barSize={14} isAnimationActive={!reduced} />
          </BarChart></ResponsiveContainer>
        </div> : <div className="chart-empty category-chart"><ListFilter size={23} /><span>{empty}</span></div>}
      </section>
    </div>
    <section className="surface recent-section">
      <div className="card-heading"><span className="small-icon"><Clock3 size={17} /></span><div><h2>Recent scans</h2><p>Expand a scan to view its details.</p></div></div>
      {!recent.length ? <div className="recent-empty"><Radar size={22} />{fetching ? 'Loading recent scans…' : token ? 'No scans in your history yet.' : 'Sign in to see your saved scans.'}</div> :
        <div className="recent-list"><AnimatePresence initial={false}>
          {recent.map(scan => {
            const open = expanded === scan.id
            const details = local.find(result => result.scan_id === scan.id)
            const when = new Date(scan.created_at)
            return <motion.div className="recent-item" key={scan.id} layout initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={spring}>
              <button type="button" className="recent-row" aria-expanded={open} aria-controls={'detail-' + scan.id} onClick={() => setExpanded(open ? null : scan.id)}>
                <span><strong>{typeLabel(scan.input_type)}</strong><small>{scan.preview}</small></span><RiskBadge label={scan.risk_label} />
                <time dateTime={scan.created_at}>{when.toLocaleDateString()}</time><ChevronDown size={17} className={open ? 'turned' : ''} />
              </button>
              <AnimatePresence initial={false}>{open && <motion.div className="recent-detail" id={'detail-' + scan.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                <strong>Scan #{scan.id} · {scan.risk_score}% threat score</strong><p>{scan.preview}</p><time dateTime={scan.created_at}>{when.toLocaleString()}</time>{details && <p>{details.explanation}</p>}
              </motion.div>}</AnimatePresence>
            </motion.div>
          })}
        </AnimatePresence></div>}
    </section>
    <section aria-labelledby="tool-title"><div className="section-title"><h2 id="tool-title">Quick access</h2><span className="mono"><Crosshair size={14} /> DETECTION TOOLS</span></div>
      <div className="tool-grid">{scanners.map(({ to, label, icon: Icon, desc }) => <Link key={to} className="surface tool-link" to={to}><span className="small-icon"><Icon size={18} /></span><span><strong>{label}</strong><small>{desc}</small></span><ArrowRight size={16} /></Link>)}</div>
    </section>
  </div>
}
