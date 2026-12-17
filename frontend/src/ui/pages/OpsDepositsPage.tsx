import { useEffect, useMemo, useRef, useState } from 'react';
import {
  BadgeAlert,
  BadgeCheck,
  BadgeDollarSign,
  CalendarClock,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Download,
  FileText,
  LucideIcon,
  Phone,
  Search,
  SlidersHorizontal,
  X,
} from 'lucide-react';
import { OpsDepositHoldsFactory } from '../../application/OpsDepositHoldsFactory';
import {
  DepositHold,
  DepositHoldsSnapshot,
  DepositMetric,
  DepositStatusOption,
  ExpiringDepositHold,
  type DepositHoldAction,
  type DepositHoldTone,
  type DepositRiskTone,
  type DepositStatusTone,
} from '../../domain/depositHolds';
import './ops-deposits-page.css';

const metricIcons: Record<DepositHoldTone, LucideIcon> = {
  green: BadgeDollarSign,
  orange: CalendarClock,
  blue: BadgeCheck,
  red: BadgeAlert,
  purple: BadgeDollarSign,
};

function DepositSparkline({ metric }: { metric: DepositMetric }) {
  return (
    <svg className="deposit-v4-sparkline" viewBox="0 0 220 52" preserveAspectRatio="none" aria-hidden="true">
      <path className="deposit-v4-sparkline__line" d={metric.points} />
    </svg>
  );
}

function DepositMetricCard({ metric }: { metric: DepositMetric }) {
  const Icon = metricIcons[metric.tone];
  return (
    <article className={`deposit-v4-metric deposit-v4-tone--${metric.tone}`}>
      <div className="deposit-v4-metric-body">
        <span className="deposit-v4-icon"><Icon size={18} /></span>
        <div>
          <small>{metric.label}</small>
          <strong>{metric.value}</strong>
          <em>{metric.trend}</em>
        </div>
      </div>
      {metric.points && <DepositSparkline metric={metric} />}
    </article>
  );
}

function csvCell(value: string | number): string {
  const raw = String(value ?? '').replace(/\r/g, ' ');
  const normalized = /^\s*[=+@-]|^[\t\n]/.test(raw) ? "'" + raw : raw;
  return /[",\n]/.test(normalized) ? `"${normalized.replace(/"/g, '""')}"` : normalized;
}

function exportDepositLedger(rows: DepositHold[]) {
  const headings = ['Hold', 'Type', 'Guest', 'Email', 'Reservation', 'Listing', 'Amount', 'Currency', 'Status', 'Requested', 'Scheduled capture'];
  const body = rows.map((row) => [
    row.holdDisplayNumber, row.kindLabel,
    row.guestName,
    row.email,
    row.reservation.requestKey || row.reservation.number,
    row.reservation.listing,
    (row.money.cents / 100).toFixed(2),
    row.money.currency,
    row.statusLabel,
    `${row.requestedDate} ${row.requestedTime}`.trim(),
    `${row.captureDate} ${row.captureTime}`.trim(),
  ]);
  const csv = [headings, ...body].map((line) => line.map(csvCell).join(',')).join('\n');
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = `mladis-deposit-holds-${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function avatarTone(row: DepositHold): DepositHoldTone {
  if (row.statusTone === 'failed') return 'red';
  if (row.riskTone === 'medium') return 'orange';
  if (row.source === 'stay') return 'blue';
  return 'green';
}

function Avatar({ initials, tone }: { initials: string; tone: DepositHoldTone }) {
  return <span className={`deposit-v4-avatar deposit-v4-avatar--${tone}`}>{initials}</span>;
}

function StatusBadge({ label, tone }: { label: string; tone: DepositStatusTone }) {
  return <span className={`deposit-v4-status deposit-v4-status--${tone}`}>{label}</span>;
}

function RiskBadge({ label, tone }: { label: string; tone: DepositRiskTone }) {
  return <span className={`deposit-v4-risk deposit-v4-risk--${tone}`}>{label}</span>;
}

function DepositsTable({
  selectedId,
  onSelect,
  rows,
  totalRows,
  page,
  totalPages,
  pageStart,
  pageEnd,
  status,
  statusOptions,
  query,
  onQueryChange,
  onStatusChange,
  onPageChange,
  onClear, onSize, size, kind, onKind, dueOnly,
}: {
  selectedId: string;
  onSelect: (id: string) => void;
  rows: DepositHold[];
  totalRows: number;
  page: number;
  totalPages: number;
  pageStart: number;
  pageEnd: number;
  status: string;
  statusOptions: DepositStatusOption[];
  query: string;
  onQueryChange: (query: string) => void;
  onStatusChange: (status: string) => void;
  onPageChange: (page: number) => void;
  dueOnly: boolean;
  onClear: () => void;
  onSize: (size: number) => void;
  size: number;
  kind: string;
  onKind: (kind: string) => void;
}) {
  const start = Math.max(1, Math.min(page - 2, totalPages - 4));
  const pageNumbers = Array.from({ length: Math.min(5, totalPages) }, (_, index) => index + start);
  const scroll = useRef<HTMLDivElement>(null);
  useEffect(() => { scroll.current?.scrollTo(0, 0); }, [page, size, status, query, kind]);

  return (
    <section className="deposit-v4-table-card">
      <div className="deposit-v4-table-toolbar">
        <label className="deposit-v4-search">
          <Search size={15} />
          <input
            aria-label="Search deposits"
            onChange={(event) => onQueryChange(event.target.value)}
            placeholder="Search by guest name, email, reservation #..."
            value={query}
          />
        </label>
        <select aria-label="Hold type" value={kind} onChange={e => onKind(e.target.value)}>
          <option value="">All types</option>
          <option value="damage">Damage deposits</option>
          <option value="stay">Stay payments</option>
        </select>
        <label className="deposit-v4-status-filter">
          <SlidersHorizontal size={15} />
          <select
            id="deposit-status-filter"
            aria-label="Filter deposits by status"
            onChange={(event) => onStatusChange(event.target.value)}
            value={status}
          >
            {statusOptions.map((option) => (
              <option key={option.value || 'all'} value={option.value}>
                {option.label} ({option.count})
              </option>
            ))}
          </select>
        </label>
        <button type="button" className="deposit-v4-filter-button" onClick={onClear} disabled={!query && !status && !kind && !dueOnly}>Clear</button>
      </div>

      <div ref={scroll} className="deposit-v4-table-scroll ops-data-pane" tabIndex={0} role="region" aria-label="Deposits table">
        <table>
          <colgroup>
            <col style={{ width: '34px' }} />
            <col style={{ width: '19%' }} />
            <col style={{ width: '13%' }} />
            <col style={{ width: '20%' }} />
            <col style={{ width: '12%' }} />
            <col style={{ width: '13%' }} />
            <col style={{ width: '13%' }} />
            <col style={{ width: '8%' }} />
            <col style={{ width: '10%' }} />
          </colgroup>
          <thead>
            <tr>
              <th className="deposit-v4-check-cell" aria-label="Details" />
              <th>Guest</th>
              <th>Hold / stay</th>
              <th>Listing</th>
              <th>Hold Amount</th>
              <th>Requested Date <span aria-hidden="true">↓</span></th>
              <th>Scheduled capture</th>
              <th>Risk</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {!rows.length && <tr><td colSpan={9}>No matching holds.</td></tr>}
            {rows.map((row) => (
              <tr className={row.id === selectedId ? 'is-selected' : ''} key={row.id} onClick={() => onSelect(row.id)}>
                <td className="deposit-v4-check-cell">
                  <button className={`deposit-v4-check ${row.id === selectedId ? 'is-checked' : ''}`} type="button" aria-pressed={row.id === selectedId} aria-label={`Details ${row.holdDisplayNumber}`}>
                    {row.id === selectedId && <CheckCircle2 size={13} />}
                  </button>
                </td>
                <td data-label="Guest">
                  <div className="deposit-v4-guest-cell">
                    <Avatar initials={row.initials} tone={avatarTone(row)} />
                    <span><strong>{row.guestName}</strong><small>{row.email}</small></span>
                  </div>
                </td>
                <td data-label="Hold / stay"><strong>{row.holdDisplayNumber} / {row.source === 'damage' ? 'Damage' : 'Stay'}</strong><small>{row.reservation.number}</small></td>
                <td data-label="Listing">{row.reservation.listing}</td>
                <td data-label="Hold Amount"><strong>{row.money.display}</strong><small>{row.money.currency}</small></td>
                <td data-label="Requested Date">{row.requestedDate}<small>{row.requestedTime}</small></td>
                <td data-label="Scheduled capture">{row.captureDate || 'Not scheduled'}<small>{row.captureTime}</small></td>
                <td data-label="Risk"><RiskBadge label={row.risk} tone={row.riskTone} /></td>
                <td data-label="Status"><StatusBadge label={row.statusLabel} tone={row.statusTone} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <footer className="deposit-v4-table-footer">
        <span>{pageStart} to {pageEnd} of {totalRows}</span>
        <select aria-label="Rows per page" value={size} onChange={e => onSize(Number(e.target.value))}>
          {[10, 25, 50, 100].map(n => <option key={n} value={n}>{n} rows</option>)}
        </select>
        {totalPages > 1 && (
          <nav aria-label="Deposit pagination">
            <button
              type="button"
              aria-label="Previous page"
              disabled={page === 1}
              onClick={() => onPageChange(page - 1)}
            >
              <ChevronLeft size={16} />
            </button>
            {pageNumbers.map((pageNumber) => (
              <button
                className={pageNumber === page ? 'is-active' : ''}
                key={pageNumber} aria-current={pageNumber === page ? 'page' : undefined}
                type="button"
                onClick={() => onPageChange(pageNumber)}
              >
                {pageNumber}
              </button>
            ))}
            <button
              type="button"
              aria-label="Next page"
              disabled={page === totalPages}
              onClick={() => onPageChange(page + 1)}
            >
              <ChevronRight size={16} />
            </button>
          </nav>
        )}
      </footer>
    </section>
  );
}

function ExpiringSoonPanel({ holds, onSelect, onAll }: { holds: ExpiringDepositHold[]; onSelect: (id: string) => void; onAll: () => void }) {
  const visibleHolds = holds.slice(0, 3);
  return (
    <section className="deposit-v4-expiring">
      <header>
        <h2><Clock3 size={17} /> Scheduled captures</h2>
        <button type="button" disabled={!holds.length} onClick={onAll}>View all ({holds.length})</button>
      </header>
      <div>
        {!holds.length && <small>None due within 48 hours.</small>}
        {visibleHolds.map((item) => (
          <button type="button" key={item.id} onClick={() => onSelect(item.id)}>
            <i />
            <span><strong>{item.guest}</strong><small>{item.listing}</small></span>
            <em>{item.timeLeft}</em>
          </button>
        ))}
      </div>
    </section>
  );
}

function SelectedDepositPanel({
  selected,
  onClose,
  onAction,
  busyAction,
}: {
  selected: DepositHold;
  onClose: () => void;
  onAction: (action: DepositHoldAction) => void;
  busyAction: DepositHoldAction | '';
}) {
  const firstAttempt = selected.paymentAttempts[0];
  const [pending, setPending] = useState<DepositHoldAction | ''>('');
  const panel = useRef<HTMLElement>(null);
  useEffect(() => {
    panel.current?.focus({ preventScroll: true });
    panel.current?.scrollTo(0, 0);
    panel.current?.scrollIntoView({ block: 'nearest' });
  }, [selected.id]);
  const options = selected.actions;
  const explanations = {
    review: 'Record a staff review only. This does not authorize or collect funds.',
    release: 'Release this authorization through the provider. This cannot be undone and may notify the guest.',
    'request-guest-action': 'Email ' + selected.email + ': ' + options.guest_message,
  };
  return (
    <aside className="deposit-v4-detail" tabIndex={-1} ref={panel} aria-label="Hold details"
      onKeyDown={e => { if (e.key === 'Escape' && !busyAction) pending ? setPending('') : onClose(); }}>
      <section className="deposit-v4-person-card">
        <button className="deposit-v4-close" disabled={!!busyAction} onClick={onClose} type="button" aria-label="Close selected deposit"><X size={17} /></button>
        <div className="deposit-v4-person-head">
          <Avatar initials={selected.initials} tone={avatarTone(selected)} />
          <div>
            <h2>{selected.guestName}</h2>
            <p>{selected.email}</p>
            <span>
              <Phone size={13} />
              {selected.phone || 'Phone not on file'}
              <b>{selected.holdDisplayNumber}</b>
            </span>
          </div>
        </div>

        <article className="deposit-v4-reservation-card">
          <img
            src={selected.reservation.displayImageUrl}
            alt={selected.reservation.listing}
            onError={(event) => {
              event.currentTarget.hidden = true;
            }}
          />
          <div>
            <small>{selected.kindLabel}</small>
            {selected.reservation.selectableUrl && <a href={selected.reservation.selectableUrl}>Reservation {selected.reservation.requestKey}</a>}
            <h3>{selected.reservation.listing}</h3>
            <p>{selected.reservation.dateRange}{selected.reservation.nights > 0 && ' / ' + selected.reservation.nightsLabel}</p>
          </div>
        </article>

        <section className="deposit-v4-hold-facts">
          <div><small>Hold Amount</small><strong>{selected.money.withCurrency}</strong><StatusBadge label={selected.statusLabel} tone={selected.statusTone} /></div>
          <div><small>Requested</small><span>{selected.requestedDate} at {selected.requestedTime}</span></div>
          <div><small>Scheduled capture</small><span>{selected.captureDate ? selected.captureDate + ' ' + selected.captureTime : 'Not scheduled'} <em>{selected.captureTimeLeft}</em></span></div>
        </section>

        <section className="deposit-v4-timeline">
          <h3>Authorization Timeline</h3>
          <ol>
            {selected.timeline.map((item) => (
              <li className={`deposit-v4-tone--${item.tone}`} key={`${selected.id}-${item.title}`}>
                <i />
                <div><strong>{item.title}</strong><small>{item.timestamp}</small></div>
                <p>{item.note}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="deposit-v4-payment">
          <header>
            <h3>Payment record</h3>
            {firstAttempt && (
              <a href={firstAttempt.paymentUrl}>
                {firstAttempt.canOpenPayment ? 'View payment' : 'View payments workspace'}
              </a>
            )}
          </header>
          {firstAttempt ? (
            <article>
              <span className="deposit-v4-card-brand">{firstAttempt.brand}</span>
              <div><strong>{firstAttempt.method}</strong><StatusBadge label={firstAttempt.status} tone={firstAttempt.statusTone} /></div>
              <time>{firstAttempt.timestamp}</time>
              <small>{firstAttempt.authId ? 'Reference ' + firstAttempt.authId : 'No authorization reference'}</small>
            </article>
          ) : (
            <p className="deposit-v4-muted">No provider attempt has been linked yet.</p>
          )}
        </section>

        <section className="deposit-v4-actions">
          {pending ? (
            <>
              <p>{selected.holdDisplayNumber} / {selected.money.withCurrency}: {explanations[pending]}</p>
              <div>
                <button type="button" disabled={!!busyAction} onClick={() => setPending('')}>Cancel</button>
                <button type="button" className="deposit-v4-primary" disabled={!!busyAction}
                  onClick={() => { onAction(pending); setPending(''); }}>Confirm {pending === 'request-guest-action' ? 'email' : pending}</button>
              </div>
            </>
          ) : (
            <>
              <button className="deposit-v4-primary" disabled={!options.can_review || !!busyAction}
                onClick={() => setPending('review')} type="button">
                {busyAction ? 'Updating...' : options.reviewed ? 'Reviewed' : 'Record review'}
              </button>
              <div>
                <button disabled={!selected.canRelease || !!busyAction} onClick={() => setPending('release')}
                  title={options.release_reason} type="button">Release hold</button>
                <button disabled={!selected.canRequestGuestAction || !!busyAction}
                  onClick={() => setPending('request-guest-action')} title={options.guest_reason} type="button">Request guest action</button>
              </div>
              <small>{[options.release_reason, options.guest_reason].filter(Boolean).join(' ')}</small>
              {selected.receipt.canGenerate && selected.receipt.viewUrl ? (
                <div>
                  <a className="deposit-v4-action-link" href={selected.receipt.viewUrl}><FileText size={14}/>Stay statement</a>
                    <small>Not proof of deposit release or refund.</small>
                  <a className="deposit-v4-action-link" href={selected.receipt.downloadUrl}><Download size={14}/>Download</a>
                </div>
              ) : <small>Stay statement unavailable: {selected.receipt.disabledReason}</small>}
            </>
          )}
        </section>
      </section>
    </aside>
  );
}

export function OpsDepositsPage() {
  const service = useMemo(() => OpsDepositHoldsFactory.create(), []);
  const [snapshot, setSnapshot] = useState<DepositHoldsSnapshot | null>(null);
  const [selectedId, setSelectedId] = useState('');
  const [query, setQuery] = useState(() => new URLSearchParams(window.location.search).get('search')?.trim() || '');
  const [status, setStatus] = useState(() => new URLSearchParams(window.location.search).get('status')?.trim() || '');
  const [page, setPage] = useState(1);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [busyAction, setBusyAction] = useState<DepositHoldAction | ''>('');

  const [pageSize, setPageSize] = useState(10);
  const [kind, setKind] = useState('');
  const [dueOnly, setDueOnly] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const [loading, setLoading] = useState(false);
  const [advanced, setAdvanced] = useState(false);
  const opener = useRef<HTMLElement | null>(null);
  const table = useRef<HTMLDivElement>(null);
  const notice = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (error || message) notice.current?.scrollIntoView({block: 'nearest'});
  }, [error, message]);
  useEffect(() => {
    let active = true;
    const params = new URLSearchParams(window.location.search);
    setLoading(true);
    setError('');
    service.loadDeposits()
      .then((nextSnapshot) => {
        if (!active) return;
        setSnapshot(nextSnapshot);
        // Resolve incoming Payments links only after the filtered rows exist.
        if (refresh) return;
        const hold = params.get('hold')?.trim();
        if (!hold) return;
        const rows = service.filterDeposits(nextSnapshot.rows, params.get('search')?.trim() || '', params.get('status')?.trim() || '');
        const index = rows.findIndex(row => row.id === hold);
        if (index < 0) setError('Hold not found in this view.');
        if (index >= 0) {
          setPage(Math.floor(index / pageSize) + 1);
          setSelectedId(hold);
        }
      })
      .catch(() => { if (active) setError('Could not refresh holds. Check your sign-in and try again.'); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [service, refresh]);

  const visibleRows = useMemo(() => {
    if (!snapshot) return [];
    const due = new Set(snapshot.expiringHolds.map(hold => hold.id));
    return service.filterDeposits(snapshot.rows, query, status).filter(row =>
      (!kind || row.source === kind) && (!dueOnly || due.has(row.id)));
  }, [query, service, snapshot, status, kind, dueOnly]);
  const totalPages = Math.max(1, Math.ceil(visibleRows.length / pageSize));
  const safePage = Math.min(page, totalPages);
  const pageStart = visibleRows.length ? ((safePage - 1) * pageSize) + 1 : 0;
  const pageEnd = Math.min(safePage * pageSize, visibleRows.length);
  const pagedRows = useMemo(
    () => visibleRows.slice((safePage - 1) * pageSize, safePage * pageSize),
    [safePage, pageSize, visibleRows],
  );

  useEffect(() => {
    if (page !== safePage) setPage(safePage);
  }, [page, safePage]);

  useEffect(() => {
    if (selectedId && pagedRows.some((row) => row.id === selectedId)) return;
    if (selectedId) setSelectedId('');
  }, [pagedRows, selectedId]);

  const selected = snapshot?.rows.find((row) => row.id === selectedId) || null;

  function toggleSelected(id: string) {
    if (busyAction) return;
    opener.current = document.activeElement as HTMLElement;
    setSelectedId(current => current === id ? '' : id);
  }

  function clearFilters() {
    setPage(1);
    setKind('');
    setDueOnly(false);
    setQuery('');
    setStatus('');
    setSelectedId('');
  }

  function selectVisibleHold(id: string) {
    if (!snapshot || busyAction) return;
    const index = snapshot.rows.findIndex(row => row.id === id);
    if (index < 0) return;
    clearFilters();
    setPage(Math.floor(index / pageSize) + 1);
    toggleSelected(id);
  }

  function updateQuery(nextQuery: string) {
    setQuery(nextQuery);
    setPage(1);
  }

  function updateStatus(nextStatus: string) {
    setStatus(nextStatus);
    setPage(1);
  }

  async function applyAction(action: DepositHoldAction) {
    if (!selected || busyAction || loading) return;
    setBusyAction(action);
    setMessage('');
    setError('');
    try {
      const nextSnapshot = await service.applyAction(selected, action);
      setSnapshot(nextSnapshot);
      setSelectedId(selected.id);
      const result = { review: 'Review recorded. No money moved.', release: 'Authorization released.', 'request-guest-action': 'Email accepted for delivery.' };
      setMessage(selected.holdDisplayNumber + ': ' + result[action]);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update that deposit hold.');
    } finally {
      setBusyAction('');
    }
  }

  if (error && !snapshot) {
    return (
      <main tabIndex={0} aria-label="Deposits" className="dashboard-content deposit-v4-page">
        <section className="dashboard-error" role="alert">{error} <button onClick={() => setRefresh(refresh + 1)}>Retry</button></section>
      </main>
    );
  }

  if (!snapshot) {
    return (
      <main tabIndex={0} aria-label="Deposits" className="dashboard-content deposit-v4-page">
        <section className="deposit-v4-person-card">Loading deposits...</section>
      </main>
    );
  }

  return (
    <main tabIndex={0} aria-label="Deposits" className="dashboard-content deposit-v4-page">
      <section className="deposit-v4-titlebar">
        <div>
          <h1>Deposits &amp; Holds</h1>
          <p>Manage security deposits, authorization holds, releases, and exceptions.</p>
        </div>
        <div className="deposit-v4-title-actions">
          <button type="button" disabled={!!busyAction || loading} onClick={() => {setMessage(''); setRefresh(refresh + 1);}}>
            {loading ? 'Refreshing...' : 'Refresh'}
          </button>
          <button aria-expanded={advanced} aria-controls="hold-filters" onClick={() => setAdvanced(!advanced)} type="button">
            <SlidersHorizontal size={16} /> {dueOnly ? "Filters (due)" : "Filters"}
          </button>
          <button disabled={!visibleRows.length}
            onClick={() => exportDepositLedger(visibleRows)}
            title={`Export ${visibleRows.length} visible deposit holds`}
            type="button"
          >
            <Download size={16} /> Export
          </button>
        </div>
      </section>

      {(message || error) && <div ref={notice} role={error ? 'alert' : 'status'}
        className={'deposit-v4-alert deposit-v4-alert--' + (error ? 'error' : 'success')}>{error || message}</div>}

      <section className="deposit-v4-summary-row">
        <div className="deposit-v4-metric-grid">
          {snapshot.summaryCards.map((metric) => <DepositMetricCard metric={metric} key={metric.label} />)}
        </div>
        <ExpiringSoonPanel holds={snapshot.expiringHolds} onSelect={selectVisibleHold} onAll={() => {
          clearFilters(); setDueOnly(true); setAdvanced(true);
          table.current?.scrollIntoView({block:'nearest'});
        }} />
      </section>

      <section className={`deposit-v4-workspace ${selected ? 'deposit-v4-workspace--detail-open' : 'deposit-v4-workspace--no-detail'}`}>
        <div className="deposit-ledger" ref={table}>
        <div id="hold-filters" hidden={!advanced}>
          <label><input type="checkbox" checked={dueOnly} onChange={e => {setDueOnly(e.target.checked); setPage(1);}}/> Capture due within 48 hours or overdue</label>
        </div>
        <DepositsTable
          dueOnly={dueOnly} kind={kind} onKind={value => {setKind(value); setPage(1);}}
          onClear={clearFilters} size={pageSize} onSize={n => {setPageSize(n); setPage(1);}}
          selectedId={selectedId}
          onSelect={toggleSelected}
          rows={pagedRows}
          totalRows={visibleRows.length}
          page={safePage}
          totalPages={totalPages}
          pageStart={pageStart}
          pageEnd={pageEnd}
          status={status}
          statusOptions={snapshot.statusOptions}
          query={query}
          onQueryChange={updateQuery}
          onStatusChange={updateStatus}
          onPageChange={setPage}
        />
        </div>
        {selected && (
          <SelectedDepositPanel key={selected.version}
            selected={selected}
            onClose={() => {setSelectedId(''); (opener.current?.isConnected ? opener.current : table.current?.querySelector<HTMLInputElement>('input[aria-label]'))?.focus();}}
            onAction={applyAction}
            busyAction={busyAction}
          />
        )}
      </section>
    </main>
  );
}
