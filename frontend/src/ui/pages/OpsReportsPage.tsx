import { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle, BarChart3, Building2, CalendarRange, UserPlus,
  Clock3, Download, Sparkles, Eye, Inbox, TrendingUp, Link2, MessageCircle, RefreshCw,
} from 'lucide-react';
import { ReportsFactory } from '../../application/ReportsFactory';
import type {
  ReportChannelRow,
  ReportHeatDay,
  ReportInsight,
  ReportListingShare,
  ReportMetric,
  ReportPeriodSeries,
  ReportStayRow,
  ReportWorkspace,
} from '../../domain/reports';
import './opsreports.css';

const REPORT_ICON_COMPONENTS = {
  revenue: BarChart3,
  occupancy: Building2,
  adr: Inbox,
  rating: Eye,
  maintenance: MessageCircle,
};

const REPORT_INSIGHT_ICONS = {
  trend: TrendingUp,
  link: Link2,
  warning: AlertTriangle,
};

// ── Helpers ───────────────────────────────────────────────────────────────────

const SPARK_COLORS: Record<string, string> = {
  green: '#22c55e', cyan: '#0ea5e9', violet: '#8b5cf6', orange: '#f97316', red: '#ef4444',
};

function Sparkline({ vals, color }: { vals: number[]; color: string }) {
  if (vals.length < 2) return null;
  const max = Math.max(...vals, 1);
  const W = 120, H = 28;
  const pts = vals
    .map((v, i) => `${(i / (vals.length - 1)) * W},${H - (v / max) * H * 0.88}`)
    .join(' ');
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="ops-sparkline" aria-hidden="true" preserveAspectRatio="none">
      <polyline points={pts} fill="none" stroke={color} strokeWidth="2.2"
        strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

// ── Components ────────────────────────────────────────────────────────────────

function MetricCard({ m }: { m: ReportMetric }) {
  const Icon = REPORT_ICON_COMPONENTS[m.iconKey];
  return (
    <article className={`ops-kpi ops-kpi--${m.tone}`}>
      <div className="ops-kpi__head">
        <span className="ops-kpi__icon"><Icon size={17} /></span>
        <p className="ops-kpi__label">{m.label}</p>
      </div>
      <strong className="ops-kpi__value">{m.value}</strong>
      <small className="ops-kpi__delta">{m.delta}</small>
      <Sparkline vals={m.spark} color={SPARK_COLORS[m.tone]} />
    </article>
  );
}

function TrendCard({ series }: { series: ReportPeriodSeries[] }) {
  const [index, setIndex] = useState(0);
  const [step, setStep] = useState(1);
  const source = series[index];
  const labels = source.labels.filter((_, i) => i % step === 0);
  const group = (values: number[]) => labels.map((_, i) =>
    values.slice(i * step, i * step + step).reduce((sum, n) => sum + n, 0));
  const chart = { labels, current: group(source.current), previous: group(source.previous), title:source.title };
  const span = (dates: string[], i: number) => {
    const start = dates[i * step], end = dates[Math.min(dates.length - 1, (i + 1) * step - 1)];
    return start === end ? start : start + ' to ' + end;
  };
  const total = (values: number[]) => values.reduce((sum, n) => sum + n, 0);
  const VW = 500, VH = 185;
  const PL = 44, PR = 31, PT = 10, PB = 28;
  const PW = VW - PL - PR;   // 448
  const PH = VH - PT - PB;   // 147
  const observedMax = Math.max(...chart.current, ...chart.previous, 0);
  const MAX_V = Math.max(Math.ceil(observedMax / 5) * 5, 5);
  const N = chart.labels.length;

  const cx = (i: number) => PL + (N === 1 ? 0.5 : i / (N - 1)) * PW;
  const cy = (v: number) => PT + (1 - v / MAX_V) * PH;

  const pathFor = (vals: number[]) =>
    vals.map((v, i) => `${i === 0 ? 'M' : 'L'}${cx(i).toFixed(1)},${cy(v).toFixed(1)}`).join(' ');

  const currPath = pathFor(chart.current);
  const prevPath = pathFor(chart.previous);
  const areaPath = `${currPath} L${cx(N - 1).toFixed(1)},${(PT + PH).toFixed(1)} L${cx(0).toFixed(1)},${(PT + PH).toFixed(1)} Z`;

  const yTicks = Array.from({ length: 6 }, (_, index) => (MAX_V / 5) * index);

  return (
    <article className="ops-chart-card ops-card-rev">
      <header className="ops-card-rev__hdr">
        <div>
          <select aria-label="Trend metric" value={index} onChange={e => setIndex(Number(e.target.value))}>
            {series.map((s,i) => <option key={i} value={i}>{s.title}</option>)}
          </select>
          <div className="ops-rev-legend">
            <span><i className="l-curr" />Current: {total(chart.current)}</span>
            <span><i className="l-prev" />Previous: {total(chart.previous)}</span>
          </div>
        </div>
        <select aria-label="Trend interval" value={step} onChange={e => setStep(Number(e.target.value))}>
          <option value={1}>Daily</option><option value={7}>Weekly</option>
        </select>
      </header>

      {chart.labels.length ? <svg viewBox={`0 0 ${VW} ${VH}`} className="ops-rev-svg"
           role="img" aria-label={`${chart.title} line chart`}>
        <defs>
          <linearGradient id="rev-area" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%"   stopColor="#0ea5e9" stopOpacity="0.18" />
            <stop offset="100%" stopColor="#0ea5e9" stopOpacity="0" />
          </linearGradient>
        </defs>

        {/* Horizontal grid lines + Y-axis labels (inside SVG – guaranteed alignment) */}
        {yTicks.map((v) => (
          <g key={v}>
            <line x1={PL} x2={VW - PR} y1={cy(v)} y2={cy(v)}
                  stroke="#e2e8f0" strokeWidth="0.75" />
            <text x={PL - 5} y={cy(v)} textAnchor="end" dominantBaseline="middle"
                  fontSize="12" fill="#475569" fontFamily="inherit">
              {v}
            </text>
          </g>
        ))}

        {/* Area fill */}
        <path d={areaPath} fill="url(#rev-area)" />

        {/* Previous period – dashed gray */}
        <path d={prevPath} fill="none" stroke="#8496ac" strokeWidth="1.8"
              strokeDasharray="5,4" strokeLinecap="round" strokeLinejoin="round" />

        {/* Current period – solid blue */}
        <path d={currPath} fill="none" stroke="#0ea5e9" strokeWidth="2.4"
              strokeLinecap="round" strokeLinejoin="round" />

        {N === 1 && <circle cx={cx(0)} cy={cy(chart.previous[0])} r="5" fill="#8496ac" />}
        {chart.current.map((v, i) => (
          <circle key={i} cx={cx(i)} cy={cy(v)} r={N > 60 ? 1.3 : 3} fill="#0284c7">
            <title>{span(source.labels,i)}: {v} · {span(source.priorLabels,i)}: {chart.previous[i]}</title>
          </circle>
        ))}
        {chart.labels.map((lbl, i) => (i % Math.ceil(N / 5) === 0 &&
          <text key={lbl} x={cx(i)} y={VH - 5} textAnchor="middle" fontSize="12" fill="#475569">
            {lbl.slice(5)}
          </text>
        ))}
      </svg> : <p>No reservation requests were recorded for this report period.</p>}
      <details className="report-trend-data">
        <summary>Compare with {source.priorLabels[0]} to {source.priorLabels.slice(-1)[0]}</summary>
        <div>{chart.current.map((v,i) => <p key={i}>{span(source.labels,i)}: <b>{v}</b><br/>{span(source.priorLabels,i)}: <b>{chart.previous[i]}</b></p>)}</div>
      </details>
    </article>
  );
}

function ChannelsCard({ channels, title }: { channels: ReportChannelRow[]; title: string }) {
  return (
    <article className="ops-chart-card ops-card-ch">
      <header>
        <h3>{title}</h3>
      </header>
      <div className="ops-ch-list">
        {channels.map((row) => (
          <div key={row.label} className="ops-ch-row">
            <span className="ops-ch-label">{row.label}</span>
            <div className="ops-ch-track">
              <div className="ops-ch-fill" style={{ width: `${row.pct}%` }} />
            </div>
            <b className="ops-ch-pct">{row.pct}%</b>
            <span className="ops-ch-count">{row.bookings}</span>
          </div>
        ))}
      </div>
    </article>
  );
}

function DonutCard({
  listings, note, title, totalLabel,
}: {
  listings: ReportListingShare[];
  note: string;
  title: string;
  totalLabel: string;
}) {
  let cursor = 0;
  const stops = listings.map((listing) => {
    const start = cursor;
    cursor += listing.pct;
    return `${listing.color} ${start}% ${cursor}%`;
  });
  const donutBackground = cursor > 0 ? `conic-gradient(${stops.join(', ')})` : '#e2e8f0';
  return (
    <article className="ops-chart-card ops-card-donut">
      <header>
        <h3>{title}</h3>
      </header>
      <div className="ops-donut-body">
        <div className="ops-donut ops-donut--mix" style={{ background: donutBackground }}>
          <div className="ops-donut__inner">
            <strong>{totalLabel}</strong>
            <span>Total</span>
          </div>
        </div>
        <ul className="ops-dl">
          {listings.map((l) => (
            <li key={l.label + l.color}>
              <i style={{background:l.color}} />
              <span className="odl-name">{l.label}</span>
              <b className="odl-pct">{Math.round(l.pct)}%</b>
              <span className="odl-amt">{l.amount}</span>
            </li>
          ))}
        </ul>
      </div>
      <p className="ops-donut-note">{note}</p>
    </article>
  );
}

function HeatmapCard({ heatDays }: { heatDays: ReportHeatDay[] }) {
  const months = [...new Set(heatDays.map(cell => cell.date.slice(0, 7)))];
  const [month, setMonth] = useState(months[months.length - 1]);
  const cells = heatDays.filter(cell => cell.date.startsWith(month));
  const [selected, setSelected] = useState('');
  const active = cells.find(cell => cell.date === selected) ?? cells[cells.length - 1];
  const peak = Math.max(...heatDays.map(cell => cell.count));
  return (
    <article className="ops-chart-card ops-card-heat">
      <header>
        <h3>Booked unit-nights</h3>
        <select aria-label="Calendar month" value={month} onChange={e => setMonth(e.target.value)}>
          {months.map(value => <option key={value} value={value}>
            {new Date(value + '-01T12:00:00').toLocaleDateString('en-US',{month:'short', year:'numeric'})}
          </option>)}
        </select>
      </header>
      <div className="ops-hm-grid">
        {['Sun','Mon','Tue','Wed','Thu','Fri','Sat'].map(d => <span key={d}>{d}</span>)}
        {cells.map((cell, i) => (
          <button key={cell.date} className={'ops-hm-cell ops-hm-cell--' + cell.intensity}
            style={i ? undefined : {gridColumnStart:new Date(cell.date + 'T12:00:00').getDay() + 1}}
            aria-label={cell.date + ': ' + cell.count + ' booked units'} aria-pressed={active === cell}
            onClick={() => setSelected(cell.date)}>{Number(cell.date.slice(-2))}</button>
        ))}
      </div>
      <p className="ops-hm-tz" aria-live="polite">{active.date} · {active.count} booked · Peak {peak}</p>
    </article>
  );
}

function StaysCard({ stays }: { stays: ReportStayRow[] }) {
  const columnLabels = ['Listing', 'Direct', 'Paid', 'iCal', 'Arrivals', 'Nights'];
  return (
    <article className="ops-chart-card ops-card-stays">
      <header><h3>Stays by listing</h3></header>
      <div className="ops-stays-scroll ops-data-pane" tabIndex={0} role="region" aria-label="Reports table">
        <table className="ops-stays">
          <thead><tr>{columnLabels.map(label => <th key={label}>{label}</th>)}</tr></thead>
          <tbody>
            {stays.map((stay, i) => (
              <tr key={i}>
                <td data-label={columnLabels[0]}><strong>{stay.listing}</strong></td>
                <td data-label={columnLabels[1]}>{stay.totals[0]}</td>
                <td data-label={columnLabels[2]}>{stay.totals[1]}</td>
                <td data-label={columnLabels[3]}>{stay.totals[2]}</td>
                <td data-label={columnLabels[4]}>{stay.totals[3]}</td>
                <td data-label={columnLabels[5]}>{stay.totals[4]}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!stays.length && <p>No active stays.</p>}
      </div>
      <div className="ops-stays-foot">Arrivals by source: direct, Airbnb paid history and iCal. Nights count each physical unit, including stays already in progress.</div>
    </article>
  );
}

function InsightsCard({ insights, title }: { insights: ReportInsight[]; title: string }) {
  return (
    <article className="ops-chart-card ops-card-insights">
      <header>
        <h3><Sparkles size={17} />{title}</h3>
      </header>
      <div className="ops-ins-list">
        {insights.map(({ title, body, tone, iconKey }) => {
          const Icon = REPORT_INSIGHT_ICONS[iconKey];
          return (
          <div key={title} className={`ops-ins ops-ins--${tone}`}>
            <span className="ops-ins__ico"><Icon size={14} /></span>
            <div>
              <strong>{title}</strong>
              <p>{body}</p>
            </div>
          </div>
          );
        })}
      </div>
      <div className="ops-ins-foot">
        <Clock3 size={12} /><span>Profile creation includes imports.</span>
      </div>
    </article>
  );
}

// ── Page ──────────────────────────────────────────────────────────────────────

function ReportContent({workspace}: {workspace: ReportWorkspace}) {
  const snapshot = workspace.sourceSnapshot!;
  const finance = snapshot.summaryCards.filter(m => ['Direct collections','Airbnb host payouts','Airbnb guest links'].includes(m.label));
  const breakdowns = snapshot.charts.filter(c => c.id.endsWith('_chart') && c.id !== 'reservation_status_chart');
  function download(format: 'csv'|'json') {
    const url = URL.createObjectURL(workspace.exportFile(format));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'mladis-report-' + snapshot.reportSince + '-' + snapshot.reportUntil + '.' + format;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  return <>
    <div className="report-actions">
      <strong>{workspace.dateRangeLabel}</strong>
      {snapshot.guestImportUrl && <a href={snapshot.guestImportUrl}><UserPlus size={15}/>Load Airbnb guests</a>}
      <a href={snapshot.calendarUrl}><CalendarRange size={15}/>Calendar</a>
      <button onClick={() => download('csv')}><Download size={14}/>CSV</button>
      <button onClick={() => download('json')}><Download size={14}/>JSON</button>
    </div>
    <div className="ops-kpis" aria-label="Summary metrics">
      {workspace.metrics.map(m => <MetricCard key={m.label} m={m} />)}
    </div>
    <div className="report-money">
      {finance.map(m => <article key={m.label}><span>{m.label}</span><strong>{m.value}</strong><small>{m.caption}</small></article>)}
    </div>
    <div className="ops-charts-row">
      <TrendCard series={workspace.series}/>
      <ChannelsCard channels={workspace.channels} title="Direct requests by status"/>
      <DonutCard listings={workspace.listings} note="Check-ins during this period" title="Arrivals by listing" totalLabel={String(workspace.listingTotal)}/>
    </div>
    <div className="ops-bottom-row">
      <HeatmapCard heatDays={workspace.heatDays}/>
      <StaysCard stays={workspace.stays}/>
      <InsightsCard insights={workspace.insights} title="Report notes"/>
    </div>
    <details className="report-breakdowns">
      <summary>Traffic, guests, finance and operations</summary>
      <div>{breakdowns.map(chart => <section key={chart.id}>
        <h3>{chart.title}</h3>
        {!chart.rows.length && <p>No records</p>}
        {chart.rows.map((row, i) => <p key={i}>{row.label}<b>{row.total}</b></p>)}
      </section>)}</div>
    </details>
  </>;
}

export function OpsReportsPage() {
  const service = useMemo(() => ReportsFactory.create(), []);
  const [workspace, setWorkspace] = useState(() => service.fallbackWorkspace());
  const [request, setRequest] = useState({query:''});
  const [state, setState] = useState<'loading'|'error'|'ready'>('loading');
  const [start, setStart] = useState('');
  const [end, setEnd] = useState('');
  const [error, setError] = useState('');
  const load = (query: string) => {
    setError('');
    setState('loading');
    setRequest({query});
  };

  useEffect(() => {
    let active = true;
    service.loadWorkspace(request.query).then(data => {
      if (!active) return;
      setStart(data.sourceSnapshot!.reportSince);
      setEnd(data.sourceSnapshot!.reportUntil);
      setWorkspace(data);
      setState('ready');
    }).catch(() => { if (active) setState('error'); });
    return () => { active = false; };
  }, [request, service]);

  return (
    <main tabIndex={0} aria-label="Reports" className="dashboard-content ops-page ops-rpt">
      <div className="ops-rpt-hero">
        <h2>Reports &amp; Analytics</h2>
        <div className="report-actions">
          {[7,30,90,365].map(days => <button key={days} aria-pressed={(request.query || '?days=30') === '?days=' + days}
            onClick={() => load('?days=' + days)}>{days} days</button>)}
          <button title="Refresh report" aria-label="Refresh report" onClick={() => load(request.query)}><RefreshCw size={15}/></button>
        </div>
      </div>
      <form className="report-actions report-range" onSubmit={event => {
        event.preventDefault();
        const span = (Date.parse(end) - Date.parse(start)) / 86400000;
        if (!(span >= 0 && span < 366)) return setError('Choose a range of 1 to 366 days, start first.');
        load('?' + new URLSearchParams({start, end}));
      }}>
        <label>From<input type="date" min="1900-01-01" max="9998-12-31" required value={start} onChange={e => setStart(e.target.value)}/></label>
        <label>To<input type="date" min="1900-01-01" max="9998-12-31" required value={end} onChange={e => setEnd(e.target.value)}/></label>
        <button type="submit">Apply</button>
        {error && <span role="alert">{error}</span>}
      </form>
      {state === 'loading' && <p role="status">Loading report…</p>}
      {state === 'error' && <div className="report-actions" role="alert">Report unavailable. <button onClick={() => load(request.query)}>Retry</button></div>}
      {state === 'ready' && <ReportContent workspace={workspace}/>}
    </main>
  );
}
