import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  ChevronRight,
  Clock3,
  Download,
  FileText,
  Search,
  RefreshCw,
  ShieldCheck,
  SlidersHorizontal,
  Users,
} from 'lucide-react';
import { OpsReservationsFactory } from '../../application/OpsReservationsFactory';
import { OpsReservationsSnapshot } from '../../domain/models';
import {
  OpsReservation,
  reservationPageNumbers,
  type ReservationDetailTab,
  type ReservationStatusFilter,
} from '../../domain/reservations';

function formatTimestamp(value: string) {
  if (!value) return 'Not recorded';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'Not recorded';
  return date.toLocaleString([], {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}

function StatusBadge({ reservation }: { reservation: OpsReservation }) {
  return (
    <span className={`ops-res-v4-badge ops-res-v4-badge--${reservation.statusFilter}`}>
      {reservation.status.label}
    </span>
  );
}

function MoneyBadge({
  tone,
  label,
  amount,
}: {
  tone: 'paid' | 'hold' | 'pending' | 'none' | 'unpaid';
  label: string;
  amount: string;
}) {
  return (
    <span className={`ops-res-v4-money ops-res-v4-money--${tone}`}>
      <b>{label}</b>
      <small>{amount}</small>
    </span>
  );
}

function ReservationTabs({
  active,
  counts,
  onChange,
}: {
  active: ReservationStatusFilter;
  counts: Record<ReservationStatusFilter, number>;
  onChange: (status: ReservationStatusFilter) => void;
}) {
  const tabs: Array<{ id: ReservationStatusFilter; label: string; dot?: string }> = [
    { id: 'all', label: 'All' },
    { id: 'confirmed', label: 'Confirmed', dot: 'green' },
    { id: 'pending', label: 'Pending', dot: 'orange' },
    { id: 'hold', label: 'Hold', dot: 'yellow' },
    { id: 'cancelled', label: 'Cancelled', dot: 'red' },
    { id: 'completed', label: 'Completed', dot: 'slate' },
    { id: 'imported', label: 'Imported', dot: 'slate' },
  ];

  return (
    <div className="ops-res-v4-tabs" role="tablist" aria-label="Reservation status filters">
      {tabs.map((tab) => (
        <button
          aria-selected={active === tab.id}
          className={active === tab.id ? 'is-active' : ''}
          key={tab.id}
          onClick={() => onChange(tab.id)}
          role="tab"
          type="button"
        >
          {tab.dot && <i data-dot={tab.dot} />}
          {tab.label}
          <span>{counts[tab.id]}</span>
        </button>
      ))}
    </div>
  );
}

function WorkspaceSelect({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: string[];
  onChange: (value: string) => void;
}) {
  return (
    <label className="ops-res-v4-select">
      <span>{label}</span>
      <select aria-label={label} value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map((option) => <option key={option} value={option}>{option}</option>)}
      </select>
    </label>
  );
}

function DetailTabContent({
  selected,
  activeTab,
}: {
  selected: OpsReservation;
  activeTab: ReservationDetailTab;
}) {
  if (activeTab === 'payments') {
    if (!selected.paymentPlan.steps.length) return <p>No payment or deposit hold records.</p>;
    return (
      <>
        {selected.paymentPlan.steps.map((step) => (
          <div className="ops-res-v4-message-card" key={step.label}>
            <FileText size={18} />
            <p>
              <strong>{step.label}</strong>
              {step.amount.withCurrencySuffix()} - {step.dueLabel}
            </p>
            <time>{step.status}</time>
          </div>
        ))}
      </>
    );
  }

  if (activeTab === 'deposits') {
    return (
      <div className="ops-res-v4-message-card">
        <ShieldCheck size={18} />
        <p>
          <strong>{selected.depositHold.label}</strong>
          {selected.depositHold.amount.withCurrencySuffix()}{selected.depositHold.provider ? ` through ${selected.depositHold.provider}` : ''}
        </p>
        <time>{selected.depositHold.status}</time>
      </div>
    );
  }

  if (activeTab === 'documents') {
    return (
      <>
        <div className="ops-res-v4-message-card">
          <FileText size={18} />
          <p>
            <strong>Property Rules</strong>
            {selected.documents.propertyRulesVersion ? `Version ${selected.documents.propertyRulesVersion}` : 'No accepted version recorded'}
          </p>
          <time>{selected.documents.propertyRulesAccepted ? 'Accepted' : 'Pending'}</time>
        </div>
        <div className="ops-res-v4-message-card">
          <FileText size={18} />
          <p>
            <strong>Damage Deposit Hold Terms</strong>
            {selected.documents.damageTermsVersion ? `Version ${selected.documents.damageTermsVersion}` : 'No accepted version recorded'}
          </p>
          <time>{selected.documents.damageTermsAccepted ? 'Accepted' : 'Pending'}</time>
        </div>
        <a href={`/ops/payments/?search=${encodeURIComponent(selected.requestKey)}`}>View transaction documents</a>
      </>
    );
  }

  if (activeTab === 'activity') {
    return (
      <>
        {selected.timeline.map((event) => (
          <div className="ops-res-v4-message-card" key={`${event.type}-${event.timestamp}-${event.label}`}>
            <Clock3 size={18} />
            <p>
              <strong>{event.label}</strong>
              {event.note}
            </p>
            <time>{formatTimestamp(event.timestamp)}</time>
          </div>
        ))}
      </>
    );
  }

  return (
    <>
      {!selected.messages.items.length && <p>No guest message recorded.</p>}
      {selected.messages.items.map((message) => (
        <div className={`ops-res-v4-message-card${message.fromStaff ? ' is-reply' : ''}`} key={message.id}>
          <div className={`ops-res-v4-avatar is-small${message.fromStaff ? ' is-owner' : ''}`}>
            {message.fromStaff ? 'ML' : selected.initials}
          </div>
          <p>
            <strong>{message.senderLabel}</strong>
            {message.body}
          </p>
          <time>{formatTimestamp(message.timestamp)}</time>
        </div>
      ))}
    </>
  );
}

function ReservationDetailPanel({
  selected,
  activeTab,
  onTabChange,
  onStatusChange,
  updating,
}: {
  selected: OpsReservation | undefined;
  activeTab: ReservationDetailTab;
  onTabChange: (tab: ReservationDetailTab) => void;
  onStatusChange: (status: 'reviewing' | 'confirmed' | 'cancelled') => void;
  updating: boolean;
}) {
  if (!selected) {
    return (
      <section className="ops-res-v4-detail is-empty">
        <Users size={24} />
        <h3>Select a reservation</h3>
        <p>Choose a row to review guest details, messages, payments, deposits, and documents.</p>
      </section>
    );
  }

  const tabs: ReservationDetailTab[] = ['messages', 'payments', 'deposits', 'documents', 'activity'];
  const depositUrl = `/ops/deposits/?search=${encodeURIComponent(selected.requestKey)}`;
  const paymentsUrl = `/ops/payments/?search=${encodeURIComponent(selected.requestKey)}`;

  return (
    <section className="ops-res-v4-detail" aria-label="Reservation details" tabIndex={0} key={selected.key}>
      <aside className="ops-res-v4-guest-card">
        <div className="ops-res-v4-avatar">{selected.initials}</div>
        <div>
          <h3>{selected.guest.name}</h3>
          <small>{selected.requestKey}</small>
          <StatusBadge reservation={selected} />
          <p>{selected.guest.contactLabel}</p>
          <small>{selected.guest.country}</small>
        </div>
        <div className="ops-res-v4-mini-actions">
          {selected.guest.profileAdminUrl && <a href={selected.guest.profileAdminUrl}>View profile</a>}
          {selected.admin.quote_url && <a href={selected.admin.quote_url}>Send reviewed quote</a>}
          {selected.guest.threadUrl && <a href={selected.guest.threadUrl} target="_blank" rel="noreferrer">Message guest</a>}
        </div>
        {selected.canTransitionStatus() && (
          <div className="ops-res-v4-mini-actions" aria-label="Reservation actions">
            {!['reviewing', 'confirmed'].includes(selected.status.value) && <button type="button" disabled={updating} onClick={() => onStatusChange('reviewing')}>Mark reviewing</button>}
            {selected.status.value !== 'confirmed' && <button type="button" disabled={updating} onClick={() => onStatusChange('confirmed')}>Confirm reservation</button>}
            <button type="button" className="is-danger" disabled={updating} onClick={() => onStatusChange('cancelled')}>Cancel reservation</button>
          </div>
        )}
        <section>
          <header>
            <strong>Booking Summary</strong>
            {selected.admin.record_url && <a href={selected.admin.record_url}>Edit</a>}
          </header>
          <dl>
            <dt>Listing</dt>
            <dd>{selected.stay.name}</dd>
            <dt>Check-in / Out</dt>
            <dd>{selected.dates.displayRange}</dd>
            <dt>Nights</dt>
            <dd>{selected.dates.nightsLabel}</dd>
            <dt>Guests</dt>
            <dd>{selected.guestCountSummary}</dd>
            <dt>Total Amount</dt>
            <dd>{selected.paymentPlan.total.withCurrencySuffix()}</dd>
          </dl>
        </section>
      </aside>

      <div className="ops-res-v4-message-panel">
        <nav aria-label="Reservation detail tabs">
          {tabs.map((tab) => (
            <button
              className={activeTab === tab ? 'is-active' : ''}
              key={tab}
              onClick={() => onTabChange(tab)}
              type="button"
            >
              {tab[0].toUpperCase() + tab.slice(1)}
            </button>
          ))}
        </nav>

        <DetailTabContent selected={selected} activeTab={activeTab} />
      </div>

      <aside className="ops-res-v4-deposit-panel">
        <header>
          <h3>Deposit Hold</h3>
          <span>{selected.depositHold.label}</span>
        </header>
        <strong>{selected.depositHold.amount.withCurrencySuffix()}</strong>
        <p>{selected.depositHold.status === 'not_requested' ? 'No hold has been requested.' : selected.depositHold.status === 'none' ? 'No deposit hold record.' : `Recorded for ${selected.guest.name}`}</p>
        {selected.depositHold.expiresAt && <small><Clock3 size={14} /> {selected.depositHold.expiresAt}</small>}
        <div className="ops-res-v4-related-links">
          <a href={depositUrl}>Open deposit hold</a>
          <a href={paymentsUrl}>Open payments</a>
        </div>
        <section>
          <h4>Payment Timeline</h4>
          {!selected.paymentPlan.steps.length && <p>No financial activity recorded.</p>}
          <ol>
            {selected.paymentPlan.steps.map((step) => (
              <li key={step.label}>
                <i />
                <span>{step.label}</span>
                <em>{step.amount.display}</em>
              </li>
            ))}
          </ol>
        </section>
      </aside>
    </section>
  );
}

export function OpsReservationsPage() {
  const service = useMemo(() => OpsReservationsFactory.create(), []);
  const [snapshot, setSnapshot] = useState<OpsReservationsSnapshot | null>(null);
  const [error, setError] = useState('');
  const [search, setSearch] = useState(() => new URLSearchParams(window.location.search).get('search') || '');
  const [selectedStatus, setSelectedStatus] = useState<ReservationStatusFilter>('all');
  const [selectedKey, setSelectedKey] = useState(() => new URLSearchParams(window.location.search).get('selected') || '');
  const [listingFilter, setListingFilter] = useState('All listings');
  const [channelFilter, setChannelFilter] = useState('All channels');
  const [countryFilter, setCountryFilter] = useState('All countries');
  const [riskFilter, setRiskFilter] = useState('All levels');
  const [detailTab, setDetailTab] = useState<ReservationDetailTab>('messages');
  const [showAdvancedFilters, setShowAdvancedFilters] = useState(false);
  const [page, setPage] = useState(1);
  const [refreshing, setRefreshing] = useState(false);
  const [pendingAction, setPendingAction] = useState<'reviewing' | 'confirmed' | 'cancelled' | null>(null);
  const [updating, setUpdating] = useState(false);
  const [notice, setNotice] = useState(() => {
    const element = document.getElementById('mladis-reservation-notice');
    return element?.textContent ? String(JSON.parse(element.textContent)) : '';
  });
  const [actionError, setActionError] = useState('');

  const loadSnapshot = useCallback(() => {
    setRefreshing(true);
    return service
      .loadReservations()
      .then((data) => {
        setSnapshot(data);
        setError('');
      })
      .catch((caught: unknown) => {
        setError(caught instanceof Error ? caught.message : 'Could not load reservations.');
      })
      .finally(() => setRefreshing(false));
  }, [service]);

  useEffect(() => {
    loadSnapshot();
  }, [loadSnapshot]);

  const reservations = snapshot?.reservations ?? [];
  const statusCounts = useMemo(() => service.statusCounts(reservations), [reservations, service]);
  const options = useMemo(() => service.reservationOptions(reservations), [reservations, service]);
  const filteredRows = useMemo(() => service.filterReservations(reservations, {
    search,
    status: selectedStatus,
    listing: listingFilter,
    channel: channelFilter,
    country: countryFilter,
    risk: riskFilter,
  }), [channelFilter, countryFilter, listingFilter, reservations, riskFilter, search, selectedStatus, service]);

  const pageSize = 5;
  const pageCount = Math.max(1, Math.ceil(filteredRows.length / pageSize));
  const safePage = Math.min(page, pageCount);
  const visibleRows = filteredRows.slice((safePage - 1) * pageSize, safePage * pageSize);
  const selectedReservation = filteredRows.find((reservation) => (
    reservation.key === selectedKey
    || reservation.id === selectedKey
    || reservation.requestKey === selectedKey
  ));
  const pageStart = filteredRows.length === 0 ? 0 : (safePage - 1) * pageSize + 1;
  const pageEnd = Math.min(safePage * pageSize, filteredRows.length);
  const visiblePageButtons = reservationPageNumbers(safePage, pageCount);

  useEffect(() => { setPendingAction(null); setActionError(''); }, [selectedKey]);

  useEffect(() => {
    setPage(1);
  }, [channelFilter, countryFilter, listingFilter, riskFilter, search, selectedStatus]);

  useEffect(() => {
    if (page > pageCount) setPage(pageCount);
  }, [page, pageCount]);

  useEffect(() => {
    if (!snapshot || !selectedKey) return;
    if (!selectedReservation) {
      setSelectedKey('');
      setDetailTab('messages');
    }
  }, [selectedKey, selectedReservation, snapshot]);

  function resetFilters() {
    setSearch('');
    setListingFilter('All listings');
    setChannelFilter('All channels');
    setCountryFilter('All countries');
    setRiskFilter('All levels');
    setSelectedStatus('all');
  }

  function toggleSelection(reservation: OpsReservation) {
    setSelectedKey((current) => current === reservation.key ? '' : reservation.key);
    setDetailTab('messages');
  }

  function exportRows() {
    const url = URL.createObjectURL(new Blob([service.exportCsv(filteredRows)], { type: 'text/csv;charset=utf-8' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'mladis-reservations.csv';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 0);
  }

  async function applyStatus() {
    if (!pendingAction || !selectedReservation || updating) return;
    setUpdating(true);
    setActionError('');
    try {
      const updated = await service.updateStatus(selectedReservation, pendingAction);
      if (!updated) throw new Error('The server did not return the updated reservation. Refresh before retrying.');
      setNotice(`${updated.requestKey}: ${updated.status.label}. Payment and deposit records are unchanged.`);
      setPendingAction(null);
      await loadSnapshot();
    } catch (caught) {
      setActionError(caught instanceof Error ? caught.message : 'Could not update the reservation.');
    } finally {
      setUpdating(false);
    }
  }

  if (error && !snapshot) {
    return <section className="dashboard-error" role="alert"><AlertCircle /> {error} <button type="button" onClick={loadSnapshot}>Retry reservations</button></section>;
  }

  if (!snapshot) {
    return (
      <main className="dashboard-content ops-res-v4-page">
        <section className="ops-res-v4-loading" />
      </main>
    );
  }

  return (
    <main className="dashboard-content ops-res-v4-page">
      <section className="ops-res-v4-titlebar">
        <div>
          <h1>Reservations Workspace</h1>
          <p>Review real guest, stay, payment, deposit, document, and timeline records.</p>
        </div>
        <div className="ops-res-v4-title-actions">
          <button type="button" onClick={loadSnapshot} disabled={refreshing || updating} title="Refresh reservations" aria-label="Refresh reservations"><RefreshCw size={15} /></button>
          <button type="button" aria-expanded={showAdvancedFilters} aria-controls="reservation-filters"
            onClick={() => setShowAdvancedFilters((value) => !value)}>
            <SlidersHorizontal size={15} /> Filters
          </button>
          <button type="button" onClick={exportRows}><Download size={15} /> Export</button>
        </div>
      </section>

      {error && <p role="alert">{error} Showing the last loaded records.</p>}
      {notice && <p role="status">{notice}</p>}
      {pendingAction && selectedReservation && (
        <section className="ops-res-v4-filter-drawer" role="group" aria-label="Confirm reservation status change">
          <p>Change {selectedReservation.requestKey} to {pendingAction}? {selectedReservation.stay.name}: {selectedReservation.dates.displayRange}. This does not charge, capture, or release any payment or deposit.</p>
          <button type="button" disabled={updating} onClick={applyStatus}>{updating ? 'Saving...' : 'Apply status change'}</button>
          <button type="button" disabled={updating} onClick={() => { setPendingAction(null); setActionError(''); }}>Keep current status</button>
          {actionError && <p role="alert">{actionError}</p>}
        </section>
      )}

      <ReservationTabs active={selectedStatus} counts={statusCounts} onChange={setSelectedStatus} />

      <section className="ops-res-v4-workspace">
        <div className="ops-res-v4-primary">
          <section className="ops-res-v4-table-card">
            <header className="ops-res-v4-filters" id="reservation-filters" data-expanded={showAdvancedFilters}>
              <label className="ops-res-v4-search">
                <Search size={15} />
                <input
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Search by guest name, email, or confirmation #..."
                  aria-label="Search reservations"
                />
              </label>
              <WorkspaceSelect label="Listing" value={listingFilter} options={options.listings} onChange={setListingFilter} />
              <WorkspaceSelect label="Channel" value={channelFilter} options={options.channels} onChange={setChannelFilter} />
              <WorkspaceSelect label="Source Country" value={countryFilter} options={options.countries} onChange={setCountryFilter} />
              <WorkspaceSelect label="Risk Level" value={riskFilter} options={['All levels', 'Low Risk', 'Medium Risk', 'High Risk']} onChange={setRiskFilter} />
              <button type="button" aria-expanded={showAdvancedFilters} onClick={() => setShowAdvancedFilters((value) => !value)}>
                {showAdvancedFilters ? 'Hide filters' : 'More filters'}
              </button>
            </header>

            {showAdvancedFilters && (
              <div className="ops-res-v4-filter-drawer">
                <button type="button" onClick={() => setSelectedStatus('hold')}>Deposit holds</button>
                <button type="button" onClick={() => setSelectedStatus('pending')}>Needs review</button>
                <button type="button" onClick={() => setRiskFilter('Low Risk')}>Low risk</button>
                <button type="button" onClick={() => setRiskFilter('Medium Risk')}>Medium risk</button>
                <button type="button" onClick={resetFilters}>Reset all</button>
              </div>
            )}

            <div className="ops-res-v4-table-wrap" role="region" aria-label="Reservation results" tabIndex={0} key={safePage}>
              <table className="ops-res-v4-table">
                <colgroup>
                  {[5, 18, 18, 12, 5, 10, 10, 15, 7].map((width, index) => <col key={index} style={{ width: `${width}%` }} />)}
                </colgroup>
                <thead>
                  <tr>
                    <th>View</th>
                    <th>Guest</th>
                    <th>Stay / Listing</th>
                    <th>Dates</th>
                    <th>Guests</th>
                    <th>Deposit</th>
                    <th>Payment</th>
                    <th>Channel / Source</th>
                    <th>Risk</th>
                  </tr>
                </thead>
                <tbody>
                  {visibleRows.map((reservation) => (
                    <tr
                      className={selectedReservation?.key === reservation.key ? 'is-selected' : ''}
                      key={reservation.key}
                      onClick={() => toggleSelection(reservation)}
                    >
                      <td>
                        <input
                          checked={selectedReservation?.key === reservation.key}
                          onClick={(event) => event.stopPropagation()}
                          onChange={() => toggleSelection(reservation)}
                          type="radio"
                          name="reservation-detail"
                          aria-label={`View ${reservation.requestKey}`}
                        />
                      </td>
                      <td data-label="Guest">
                        <div className="ops-res-v4-guest">
                          <span className="ops-res-v4-avatar">{reservation.initials}</span>
                          <span>
                            <strong>{reservation.guest.name}</strong>
                            <small>{reservation.requestKey}</small>
                            <small>{reservation.guest.contactLabel}</small>
                          </span>
                        </div>
                      </td>
                      <td data-label="Stay / Listing">
                        <strong>{reservation.stay.name}</strong>
                        <small>#{reservation.stay.displayId}</small>
                      </td>
                      <td data-label="Dates">
                        <span>{reservation.dates.displayRange}</span>
                        <small>{reservation.dates.nightsLabel}</small>
                      </td>
                      <td data-label="Guests"><strong>{reservation.guestsLabel}</strong> <Users size={13} /></td>
                      <td data-label="Deposit">
                        <MoneyBadge
                          tone={reservation.depositHold.tone}
                          label={reservation.depositHold.label}
                          amount={reservation.depositHold.amount.withCurrencySuffix()}
                        />
                      </td>
                      <td data-label="Payment">
                        <MoneyBadge
                          tone={reservation.paymentPlan.tone}
                          label={reservation.paymentPlan.label}
                          amount={reservation.paymentPlan.total.withCurrencySuffix()}
                        />
                      </td>
                      <td data-label="Channel / Source">
                        <span>{reservation.channel}</span>
                        <small>{reservation.guest.country}</small>
                      </td>
                      <td data-label="Risk"><span className={`ops-res-v4-risk ops-res-v4-risk--${reservation.risk.level}`}>{reservation.risk.label}</span></td>
                    </tr>
                  ))}
                  {!visibleRows.length && <tr><td colSpan={9}>No reservations match these filters.</td></tr>}
                </tbody>
              </table>
            </div>

            <footer className="ops-res-v4-table-footer">
              <span>Showing {pageStart} to {pageEnd} of {filteredRows.length} results</span>
              <div>
                <button
                  type="button"
                  aria-label="Previous page"
                  disabled={safePage === 1}
                  onClick={() => {
                    setSelectedKey('');
                    setPage((value) => Math.max(1, value - 1));
                  }}
                >
                  <ChevronRight size={14} />
                </button>
                {visiblePageButtons.map((pageNumber, index) => (
                  <span className="ops-res-v4-page-number" key={pageNumber}>
                  {index > 0 && pageNumber > visiblePageButtons[index - 1] + 1 && <span aria-hidden="true">...</span>}
                  <button
                    className={safePage === pageNumber ? 'is-active' : ''}
                    aria-label={`Page ${pageNumber}`}
                    aria-current={safePage === pageNumber ? 'page' : undefined}
                    type="button"
                    onClick={() => {
                      setSelectedKey('');
                      setPage(pageNumber);
                    }}
                  >
                    {pageNumber}
                  </button>
                  </span>
                ))}
                <button
                  type="button"
                  aria-label="Next page"
                  disabled={safePage === pageCount}
                  onClick={() => {
                    setSelectedKey('');
                    setPage((value) => Math.min(pageCount, value + 1));
                  }}
                >
                  <ChevronRight size={14} />
                </button>
              </div>
            </footer>
          </section>

          <ReservationDetailPanel
            selected={selectedReservation}
            activeTab={detailTab}
            onTabChange={setDetailTab}
            onStatusChange={setPendingAction}
            updating={updating}
          />
        </div>
      </section>
    </main>
  );
}
