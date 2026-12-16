import { CSSProperties, FormEvent, MouseEvent, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertCircle,
  BarChart3,
  Bell,
  Building2,
  CalendarDays,
  CheckCircle2,
  CheckSquare,
  ChevronLeft,
  ChevronRight,
  DollarSign,
  Filter,
  Home,
  LayoutList,
  MapPin,
  Plus,
  RefreshCw,
  Search,
  Settings,
  Shield,
  Square,
  Users,
  X,
  type LucideIcon,
} from 'lucide-react';
import { CalendarWorkspaceFactory } from '../../application/CalendarWorkspaceFactory';
import {
  CalendarGridCellPosition,
  CalendarRange,
  CalendarSelectionProjection,
  CalendarStayFilterId,
  CalendarStayVisualMeta,
  CalendarWorkspace,
  CalendarWorkspaceRowProjection,
  calendarEventTone,
  calendarFilters,
  calendarQuery,
  calendarRowDays,
  calendarTodayIso,
  daysForWeekendPreference,
  emptyRange,
  eventCoversDay,
  eventLabel,
  fullDate,
  rangeLabel,
  selectedGridCoversCell,
  sortedRange,
  reservationEntryUrl,
  periodLabel,
} from '../../domain/calendar';
import { OpsCalendarDay, OpsCalendarEvent, OpsCalendarViewMode } from '../../domain/models';
import { CalendarAnalyticsView, CalendarListView, CalendarRoomsView } from './calendar/CalendarWorkspaceViews';

type RangeState = CalendarRange;

type GridCellPosition = CalendarGridCellPosition;

type StayRowWithMeta = CalendarWorkspaceRowProjection;

type StayVisualMeta = CalendarStayVisualMeta;

type DayModalState = {
  day: OpsCalendarDay;
  row: StayRowWithMeta;
};

type SelectionModalState = CalendarSelectionProjection;

type CalendarWorkspaceSection = 'calendar' | 'list' | 'rooms' | 'analytics';
type StayFilterId = CalendarStayFilterId;

const calendarWorkspaceLinks: {
  id: CalendarWorkspaceSection;
  label: string;
  href: string;
  icon: LucideIcon;
}[] = [
  { id: 'calendar', label: 'Calendar', href: '/ops/calendar/', icon: CalendarDays },
  { id: 'list', label: 'List View', href: '/ops/calendar/list/', icon: LayoutList },
  { id: 'rooms', label: 'Rooms', href: '/ops/calendar/rooms/', icon: Building2 },
  { id: 'analytics', label: 'Analytics', href: '/ops/calendar/analytics/', icon: BarChart3 },
];

const viewModes: OpsCalendarViewMode[] = ['month', 'week', 'list'];
const viewLabels: Record<OpsCalendarViewMode, string> = {
  month: 'Month',
  week: 'Week',
  list: 'Day',
};

export function OpsCalendarPage() {
  const service = useMemo(() => CalendarWorkspaceFactory.create(), []);
  const params = useMemo(() => new URLSearchParams(window.location.search), []);
  const currentSection = useMemo<CalendarWorkspaceSection>(() => {
    const path = window.location.pathname;
    if (path.includes('/ops/calendar/list')) return 'list';
    if (path.includes('/ops/calendar/rooms')) return 'rooms';
    if (path.includes('/ops/calendar/analytics')) return 'analytics';
    return 'calendar';
  }, []);
  const [workspace, setWorkspace] = useState<CalendarWorkspace | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const requestSequence = useRef(0);
  const ignoreNextCellClick = useRef(false);
  const [actionMessage, setActionMessage] = useState('');
  const [selectedItemId, setSelectedItemId] = useState<number | null>(null);
  const [activeStayFilters, setActiveStayFilters] = useState(() => calendarFilters(params));
  const activeStayFilter = activeStayFilters.size === 1 ? [...activeStayFilters][0] : 'all';
  const [view, setView] = useState<OpsCalendarViewMode>(() => {
    const value = params.get('view') as OpsCalendarViewMode | null;
    return value && viewModes.includes(value) ? value : 'month';
  });
  const [focusDate, setFocusDate] = useState(params.get('date') || calendarTodayIso());
  const [search, setSearch] = useState('');
  const [toolbarSearchOpen, setToolbarSearchOpen] = useState(false);
  const [filterPanelOpen, setFilterPanelOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(() => params.get('panel') === 'settings');
  const [updating, setUpdating] = useState(false);
  const [updates, setUpdates] = useState(new Map<number, string>());
  const [showWeekends, setShowWeekends] = useState(params.get('weekends') !== '0');
  const query = calendarQuery(focusDate, view, activeStayFilters, showWeekends);
  const scrollRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const url = new URL(window.location.href);
    url.search = query;
    if (settingsOpen) url.searchParams.set('panel', 'settings');
    window.history.replaceState(window.history.state, '', url);
  }, [query, settingsOpen]);
  const [selectedRange, setSelectedRange] = useState<RangeState>(() => emptyRange(params.get('date') || calendarTodayIso()));
  const [dragStart, setDragStart] = useState<GridCellPosition | null>(null);
  const [dragEnd, setDragEnd] = useState<GridCellPosition | null>(null);
  const [dayModal, setDayModal] = useState<DayModalState | null>(null);
  const [selectionModal, setSelectionModal] = useState<SelectionModalState | null>(null);
  const isDraggingRef = useRef(false);
  const dragStartRef = useRef<GridCellPosition | null>(null);
  const dragEndRef = useRef<GridCellPosition | null>(null);
  const visibleRowsRef = useRef<StayRowWithMeta[]>([]);
  const viewRef = useRef<OpsCalendarViewMode>(view);
  const focusDateRef = useRef(focusDate);
  const showWeekendsRef = useRef(showWeekends);
  const workspaceRef = useRef<CalendarWorkspace | null>(null);
  const searchInputRef = useRef<HTMLInputElement | null>(null);
  const filterRef = useRef<HTMLDivElement | null>(null);

  const loadSnapshot = useCallback(async () => {
    const sequence = ++requestSequence.current;
    setLoading(true);
    try {
      const next = await service.loadWorkspace({ itemId: null, view, date: focusDate });
      if (sequence === requestSequence.current) { setWorkspace(next); setError(''); }
    } catch (caught) {
      if (sequence === requestSequence.current) setError(caught instanceof Error ? caught.message : 'Could not load calendar.');
    } finally {
      if (sequence === requestSequence.current) setLoading(false);
    }
  }, [focusDate, service, view]);

  useEffect(() => {
    void loadSnapshot();
    return () => { requestSequence.current += 1; };
  }, [loadSnapshot]);

  useEffect(() => {
    workspaceRef.current = workspace;
  }, [workspace]);

  const snapshot = workspace?.snapshot || null;

  const rowsWithMeta = useMemo<StayRowWithMeta[]>(() => (
    workspace?.rowProjections() || []
  ), [workspace]);

  const visibleRows = useMemo(() => {
    return workspace?.visibleRows({ activeStayFilters, search: currentSection === 'analytics' ? '' : search }) || [];
  }, [activeStayFilters, currentSection, search, workspace]);

  useEffect(() => {
    visibleRowsRef.current = visibleRows;
    viewRef.current = view;
    focusDateRef.current = focusDate;
    showWeekendsRef.current = showWeekends;
  }, [focusDate, showWeekends, view, visibleRows]);

  const selectedStay = useMemo(() => {
    if (!workspace) return null;
    const id = activeStayFilter === 'all' ? selectedItemId : activeStayFilter;
    return visibleRows.find(({ row }) => row.stay.id === id) || visibleRows[0] || null;
  }, [activeStayFilter, visibleRows, selectedItemId, workspace]);

  const filteredEvents = useMemo(() => {
    return workspace?.filteredEvents({ activeStayFilters, search }) || [];
  }, [activeStayFilters, search, workspace]);


  const visibleDays = workspace?.periodDays(view, focusDate, showWeekends, visibleRows[0]?.row) || [];
  const selectedVisualRows = selectionModal?.rows || [];
  const dateIndex = visibleDays.findIndex(day => day.date === focusDate);
  const focusIndex = dateIndex < 0 ? visibleDays.findIndex(day => day.date > focusDate) : dateIndex;
  useEffect(() => {
    const scroller = scrollRef.current;
    if (!scroller || loading) return;
    const centerDate = () => {
      const dates = scroller.querySelectorAll<HTMLElement>('.calendar-booking-grid__date');
      const date = dates[focusIndex < 0 ? dates.length - 1 : focusIndex];
      const corner = scroller.querySelector<HTMLElement>('.calendar-booking-grid__corner');
      if (!date || !corner) return;
      const offset = date.getBoundingClientRect().left - scroller.getBoundingClientRect().left;
      const nights = Math.max(1, Math.round((scroller.clientWidth - corner.offsetWidth) / date.offsetWidth));
      scroller.scrollLeft += offset - corner.offsetWidth - Math.floor(nights / 2) * date.getBoundingClientRect().width;
    };
    const observer = new ResizeObserver(centerDate);
    observer.observe(scroller);
    return () => observer.disconnect();
  }, [focusIndex, focusDate, view, showWeekends, loading]);
  const selectedVisualDates = selectionModal?.dates || [];
  const hiddenFilterCount = activeStayFilters.has('all') ? 0 : Math.max(rowsWithMeta.length - activeStayFilters.size, 0);
  const selectedFilterSummary = activeStayFilters.has('all')
    ? 'Showing all stays'
    : `${activeStayFilters.size} stay${activeStayFilters.size === 1 ? '' : 's'} selected`;

  function chooseFilter(nextFilter: number | 'all') {
    setSelectedItemId(nextFilter === 'all' ? null : nextFilter);
    setActiveStayFilters(new Set([nextFilter]));
  }

  function toggleStayFilter(id: number) {
    const next = activeStayFilters.has('all')
      ? new Set<StayFilterId>(rowsWithMeta.map(item => item.row.stay.id))
      : new Set(activeStayFilters);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    setSelectedItemId(null);
    setActiveStayFilters(next.size && next.size < rowsWithMeta.length ? next : new Set(['all']));
  }

  function resetFilters() {
    setSearch('');
    chooseFilter('all');
    setShowWeekends(true);
  }

  function showToolbarSearch() {
    setToolbarSearchOpen(true);
    window.setTimeout(() => searchInputRef.current?.focus(), 0);
  }

  function closeToolbarSearch() {
    setSearch('');
    setToolbarSearchOpen(false);
  }

  function selectPeriod(date: string, mode: OpsCalendarViewMode = view) {
    setFocusDate(date);
    setView(mode);
    setSelectedRange(emptyRange(date));
  }

  function beginCellDrag(event: MouseEvent<HTMLButtonElement>, rowIndex: number, colIndex: number) {
    if (event.button !== 0) return;
    event.preventDefault();
    event.currentTarget.focus({ preventScroll: true });
    const position = { rowIndex, colIndex };
    isDraggingRef.current = true;
    dragStartRef.current = position;
    dragEndRef.current = position;
    setDragStart(position);
    setDragEnd(position);
  }

  function enterCell(rowIndex: number, colIndex: number) {
    if (!isDraggingRef.current) return;
    const position = { rowIndex, colIndex };
    dragEndRef.current = position;
    setDragEnd(position);
  }

  useEffect(() => {
    function finishDrag() {
      if (!isDraggingRef.current) return;
      isDraggingRef.current = false;
      const start = dragStartRef.current;
      const end = dragEndRef.current;
      if (!start || !end) return;

      const rows = visibleRowsRef.current;
      const selection = workspaceRef.current?.selectionFromCells(rows, viewRef.current, focusDateRef.current, showWeekendsRef.current, start, end) || { rows: [], dates: [] };
      const sameCell = start.rowIndex === end.rowIndex && start.colIndex === end.colIndex;
      ignoreNextCellClick.current = !sameCell;
      window.setTimeout(() => { ignoreNextCellClick.current = false; }, 0);
      if (sameCell) {
        const row = selection.rows[0];
        const day = selection.dates[0];
        if (row && day) {
          setSelectedItemId(row.row.stay.id);
          ignoreNextCellClick.current = false;
          setSelectedRange({ start: day.date, end: day.date });
          setDayModal({ row, day });
        }
        setDragStart(null);
        setDragEnd(null);
        return;
      }

      if (selection.rows.length > 0 && selection.dates.length > 0) {
        const first = selection.dates[0].date;
        const last = selection.dates[selection.dates.length - 1].date;
        setSelectedItemId(selection.rows[0].row.stay.id);
        setSelectedRange(sortedRange(first, last));
        setSelectionModal(selection);
      }
    }

    window.addEventListener('mouseup', finishDrag);
    return () => window.removeEventListener('mouseup', finishDrag);
  }, []);

  useEffect(() => {
    if (!filterPanelOpen) return undefined;
    function closeOnOutsideClick(event: globalThis.MouseEvent) {
      if (filterRef.current && !filterRef.current.contains(event.target as Node)) {
        setFilterPanelOpen(false);
      }
    }
    function dismiss(event: KeyboardEvent) {
      if (event.key !== 'Escape') return;
      setFilterPanelOpen(false);
      filterRef.current?.querySelector('button')?.focus();
    }
    document.addEventListener('keydown', dismiss);
    document.addEventListener('mousedown', closeOnOutsideClick);
    return () => {
      document.removeEventListener('keydown', dismiss);
      document.removeEventListener('mousedown', closeOnOutsideClick);
    };
  }, [filterPanelOpen]);

  useEffect(() => {
    document.body.classList.toggle('calendar-is-dragging', isDraggingRef.current);
    return () => document.body.classList.remove('calendar-is-dragging');
  }, [dragStart, dragEnd]);

  function openCell(rowIndex: number, colIndex: number) {
    if (ignoreNextCellClick.current) { ignoreNextCellClick.current = false; return; }
    const row = visibleRows[rowIndex];
    const day = row && daysForWeekendPreference(calendarRowDays(row.row, view, focusDate), showWeekends)[colIndex];
    if (row && day) { setSelectedItemId(row.row.stay.id); setSelectedRange({ start: day.date, end: day.date }); setDayModal({ row, day }); }
  }

  const dialogOpen = Boolean(dayModal || selectionModal || settingsOpen || notificationsOpen);
  useEffect(() => {
    if (!dialogOpen) return;
    const previous = document.activeElement as HTMLElement | null;
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]');
    const focusable = () => Array.from(dialog?.querySelectorAll<HTMLElement>('button:not([disabled]),a[href],input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex="0"]') || []).filter((node) => node.getClientRects().length);
    focusable()[0]?.focus();
    const handle = (event: KeyboardEvent) => {
      if (event.key === 'Escape') { setDayModal(null); setSelectionModal(null); setSettingsOpen(false); setNotificationsOpen(false); }
      if (event.key === 'Tab') {
        const nodes = focusable(), first = nodes[0], last = nodes[nodes.length - 1];
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
      }
    };
    document.addEventListener('keydown', handle);
    return () => { document.removeEventListener('keydown', handle); previous?.focus({ preventScroll: true }); };
  }, [dialogOpen]);

  function openQuickBooking() {
    const targetRow = selectedStay || visibleRows[0];
    const targetDay = visibleDays.find((day) => day.date === selectedRange.start)
      || visibleDays.find((day) => day.date === focusDate)
      || visibleDays.find((day) => day.isToday)
      || visibleDays[0];
    if (!targetRow || !targetDay) {
      setActionMessage('Select a stay and date before creating a booking.');
      window.setTimeout(() => setActionMessage(''), 2400);
      return;
    }
    const selectedDates = visibleDays.filter((day) => day.date >= selectedRange.start && day.date <= selectedRange.end);
    const choices = [targetRow, ...visibleRows.filter(item => item !== targetRow)];
    setSelectionModal({ rows: choices, dates: selectedDates.length ? selectedDates : [targetDay] });
  }

  async function updateCalendars() {
    if (updating) return;
    setNotificationsOpen(false);
    setSettingsOpen(true);
    setUpdates(new Map());
    setUpdating(true);
    try {
      const results = await service.updateCalendars(rowsWithMeta.map(({ row }) => row.stay));
      setUpdates(results);
      await loadSnapshot();
    } finally {
      setUpdating(false);
    }
  }

  if (error) {
    return <section className="dashboard-error" role="alert"><AlertCircle /> {error}<button type="button" onClick={() => void loadSnapshot()}>Retry calendar</button></section>;
  }

  if (!workspace || !snapshot) {
    return <main className="calendar-product-shell"><section className="calendar-product-loading" /></main>;
  }

  const report = currentSection === 'analytics'
    ? workspace.analyticsProjection(visibleRows, focusDate, view, visibleDays, search) : null;
  const listingTotals = report && !activeStayFilters.has('all')
    ? workspace.analyticsProjection(rowsWithMeta, focusDate, view, visibleDays, search).stayCounts
    : report?.stayCounts;
  const reservationCount = report?.reservationEvents.length ??
    workspace.analyticsForPeriod(view, focusDate, showWeekends, { activeStayFilters, search }).reservations.length;
  return (
    <main className="calendar-product-shell calendar-product-shell--right-context" aria-busy={loading}>
      <section className="calendar-product-main">
        <header className="calendar-product-header">
          <div className="calendar-product-title">
            <h1>Booking Calendar</h1>
            <p>{periodLabel(view, focusDate, visibleDays)} · {reservationCount} {reservationCount === 1 ? 'reservation' : 'reservations'}</p>
          </div>

          <div className="calendar-product-room-stats" aria-label="Stay booking totals">
            {rowsWithMeta.map(({ row, meta }) => {
              const count = listingTotals ? listingTotals.find(s => s.id === row.stay.id)?.count ?? 0
                : row.events.filter((event) => event.type === 'reservation' && event.itemId === row.stay.id && visibleDays.some((day) => eventCoversDay(event, day.date))).length;
              return (
                <button
                  className={activeStayFilters.has(row.stay.id) ? 'is-active' : ''}
                  aria-pressed={activeStayFilters.has(row.stay.id)}
                  key={row.stay.id}
                  type="button"
                  onClick={() => chooseFilter(row.stay.id)}
                  style={{ '--room-color': meta.color, '--room-bg': meta.bgColor } as CSSProperties}
                >
                  <span /> {meta.unitLabel} · {count}
                </button>
              );
            })}
          </div>

          <div className="calendar-product-header__actions">
            <button type="button" disabled={loading} aria-label="Previous period" onClick={() => selectPeriod(snapshot.previousDate)}><ChevronLeft /></button>
            <button className="calendar-product-today" type="button" onClick={() => selectPeriod(calendarTodayIso())}>Today</button>
            <button type="button" disabled={loading} aria-label="Next period" onClick={() => selectPeriod(snapshot.nextDate)}><ChevronRight /></button>
            <div className={`calendar-product-header-search ${toolbarSearchOpen || search ? 'is-open' : ''}`}>
              {toolbarSearchOpen || search ? (
                <label>
                  <Search size={17} />
                  <input
                    ref={searchInputRef}
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === 'Escape') closeToolbarSearch();
                    }}
                    placeholder="Search stays or bookings..."
                  />
                  <button type="button" aria-label="Clear calendar search" onClick={closeToolbarSearch}><X size={16} /></button>
                </label>
              ) : (
                <button type="button" aria-label="Search calendar" onClick={showToolbarSearch}><Search /></button>
              )}
            </div>
            <button
              className={notificationsOpen ? 'is-active' : ''}
              type="button"
              aria-label="Calendar notifications"
              aria-expanded={notificationsOpen}
              onClick={() => {
                setNotificationsOpen((current) => !current);
                setSettingsOpen(false);
              }}
            >
              <Bell />
            </button>
          </div>
        </header>

        <div className={`calendar-product-toolbar ${currentSection === 'calendar' ? '' : 'calendar-product-toolbar--subview'}`}>
          <div className="calendar-product-view-switch" aria-label="Calendar views">
            {viewModes.map((mode) => (
              <button
                className={view === mode ? 'is-active' : ''}
                aria-pressed={view === mode}
                key={mode}
                type="button"
                onClick={() => {
                  setView(mode);
                  setSelectedRange(emptyRange(focusDate));
                  setDayModal(null);
                  setSelectionModal(null);
                }}
              >
                {viewLabels[mode]}
              </button>
            ))}
          </div>

          <div className="calendar-product-filter-chips">
            <button className={activeStayFilters.has('all') ? 'is-active' : ''} aria-pressed={activeStayFilters.has('all')} type="button" onClick={() => chooseFilter('all')}>
              <Home size={16} /> All
            </button>
            {rowsWithMeta.map(({ row, meta }) => (
              <button
                className={activeStayFilters.has(row.stay.id) ? 'is-active' : ''}
                aria-pressed={activeStayFilters.has(row.stay.id)}
                key={row.stay.id}
                type="button"
                onClick={() => chooseFilter(row.stay.id)}
                style={{ '--room-color': meta.color, '--room-bg': meta.bgColor } as CSSProperties}
              >
                <span /> {meta.unitLabel}
              </button>
            ))}
          </div>

          <span className="calendar-product-hint">
            {search ? `Search: ${search}` : rangeLabel(selectedRange)}
          </span>

          <div className="calendar-product-filter-wrap" ref={filterRef}>
            <button
              className={`calendar-product-filter-button ${filterPanelOpen ? 'is-active' : ''}`}
              type="button"
              aria-expanded={filterPanelOpen}
              onClick={() => setFilterPanelOpen((current) => !current)}
            >
              <Filter size={19} />
              Filter
              {hiddenFilterCount > 0 && <span className="calendar-product-filter-badge">{hiddenFilterCount}</span>}
            </button>

            {filterPanelOpen && (
              <section className="calendar-product-filter-panel" aria-label="Calendar filters">
                <header>
                  <strong>Filter Stays</strong>
                  <button type="button" onClick={resetFilters}>Reset</button>
                </header>

                <div className="calendar-product-filter-panel__rows">
                  <button
                    className={activeStayFilters.has('all') ? 'is-active' : ''}
                    type="button"
                    onClick={() => chooseFilter('all')}
                  >
                    {activeStayFilters.has('all') ? <CheckSquare size={18} /> : <Square size={18} />}
                    <span className="calendar-product-filter-dot is-neutral" />
                    <b>All</b>
                    <em>{rowsWithMeta.length} stays</em>
                  </button>
                  {rowsWithMeta.map(({ row, meta }) => {
                    const checked = activeStayFilters.has('all') || activeStayFilters.has(row.stay.id);
                    return (
                      <button
                        className={checked ? 'is-active' : ''}
                        key={row.stay.id}
                        type="button"
                        aria-pressed={checked}
                        onClick={() => toggleStayFilter(row.stay.id)}
                        style={{ '--room-color': meta.color, '--room-bg': meta.bgColor } as CSSProperties}
                      >
                        {checked ? <CheckSquare size={18} /> : <Square size={18} />}
                        <span className="calendar-product-filter-dot" />
                        <b>{meta.unitLabel}</b>
                        <em>{meta.capacityLabel}</em>
                      </button>
                    );
                  })}
                </div>

                <footer>
                  <p>Show Weekends</p>
                  <div>
                    <button className={showWeekends ? 'is-active' : ''} type="button" onClick={() => setShowWeekends(true)}>Yes</button>
                    <button className={!showWeekends ? 'is-active' : ''} type="button" onClick={() => setShowWeekends(false)}>No</button>
                  </div>
                  <small>{selectedFilterSummary}</small>
                </footer>
              </section>
            )}
          </div>
        </div>

        {currentSection === 'calendar' && (
          <>
            <div className="calendar-grid-scroll" role="region" aria-label="Stay calendar" tabIndex={0} ref={scrollRef}>
            {!visibleRows.length ? (
              <div className="calendar-empty-state">
                <p>No stays match these filters.</p>
                <button type="button" className="calendar-product-filter-button" onClick={resetFilters}>Reset filters</button>
              </div>
            ) : (
            <CalendarMatrix
              dragEnd={dragEnd}
              dragStart={dragStart}
              mode={view}
              rows={visibleRows}
              showWeekends={showWeekends}
              focusDate={focusDate}
              visibleDays={visibleDays}
              onCellEnter={enterCell}
              onCellMouseDown={beginCellDrag}
              onCellClick={openCell}
            />)}
            </div>

            <section className="calendar-product-footer">
              <article>
                <strong>{activeStayFilter === 'all' ? selectedFilterSummary : selectedStay?.meta.displayName}</strong>
                <span>{rangeLabel(selectedRange)}</span>
              </article>
              <div className="calendar-product-legend" aria-label="Calendar legend">
                <span><i className="is-available" /> Available</span>
                <span><i className="is-booked" /> Reservation</span>
                <span><i className="is-blocked" /> Blocked</span>
                <span><i className="is-priced" /> Price override</span>
              </div>
            </section>
          </>
        )}

        {currentSection === 'list' && <CalendarListView focusDate={focusDate} globalSearch={search} rows={visibleRows} view={view} visibleDays={visibleDays} workspace={workspace} onRecord={(event, date) => {
          const item = rowsWithMeta.find(({ row }) => row.stay.id === event.itemId);
          const day = item?.row.weeks.flat().find(value => value.date === date);
          if (item && day) setDayModal({ row: item, day });
        }} />}
        {currentSection === 'rooms' && <CalendarRoomsView focusDate={focusDate} globalSearch={search} rows={visibleRows} view={view} visibleDays={visibleDays} workspace={workspace} selectedStayId={selectedStay?.row.stay.id || 0} onSelectStay={setSelectedItemId} />}
        {report && <CalendarAnalyticsView focusDate={focusDate} view={view} projection={report}
          evidence={snapshot.analytics} onMonth={month => { closeToolbarSearch(); selectPeriod(month + '-01', 'month'); }} />}
      </section>

      <aside className="calendar-product-context" aria-label="Calendar workspace controls">
        <div className="calendar-product-context__head">
          <span><CalendarDays size={18} /></span>
          <div>
            <strong>Calendar</strong>
            <small>Workspace tools</small>
          </div>
        </div>

        <nav className="calendar-product-context-nav" aria-label="Calendar workspace">
          {calendarWorkspaceLinks.map(({ href, icon: Icon, id, label }) => (
            <a aria-label={label} aria-current={currentSection === id ? 'page' : undefined} className={currentSection === id ? 'is-active' : ''} href={`${href}?${query}`} key={id}>
              <Icon size={16} />
              <span>{label}</span>
            </a>
          ))}
        </nav>

        <div className="calendar-product-context__actions">
          {snapshot.canImportAirbnb && <button type="button" title="Update calendars from Airbnb" aria-label="Update calendars" disabled={loading || updating} onClick={updateCalendars}>
            <RefreshCw size={16} /><span>{updating ? 'Updating…' : 'Update calendars'}</span>
          </button>}
          <button
            type="button"
            className={settingsOpen ? 'is-active' : ''}
            aria-label="Calendar settings"
            aria-expanded={settingsOpen}
            onClick={() => {
              setSettingsOpen((current) => !current);
              setNotificationsOpen(false);
            }}
          >
            <Settings size={16} />
            <span>Settings</span>
          </button>
          <button type="button" className="calendar-product-context-booking" aria-label="New Booking" disabled={loading || !snapshot.permissions.create_reservation} onClick={openQuickBooking}>
            <Plus size={16} />
            <span>New Booking</span>
          </button>
        </div>
      </aside>

      {dayModal && (
        <CalendarDayDetailsModal
          activeDay={dayModal.day}
          initialRow={dayModal.row}
          rows={rowsWithMeta}
          workspace={workspace}
          service={service}
          onChanged={loadSnapshot}
          onClose={() => setDayModal(null)}
        />
      )}

      {selectionModal && (
        <CalendarSelectionModal
          selectedDates={selectedVisualDates}
          selectedRows={selectedVisualRows}
          onClose={() => {
            setSelectionModal(null);
            setDragStart(null);
            setDragEnd(null);
          }}
          workspace={workspace}
          service={service}
          onChanged={loadSnapshot}
        />
      )}

      <CalendarNotificationsPanel
        isOpen={notificationsOpen}
        rows={rowsWithMeta}
        events={filteredEvents}
        onClose={() => setNotificationsOpen(false)}
      />

      <CalendarSettingsPanel
        updating={updating}
        updates={updates}
        importFeed={snapshot.canImportAirbnb ? async (id, link) => {
          setUpdates(previous => { const next = new Map(previous); next.delete(id); return next; });
          const result = await service.importAirbnb(id, link);
          await loadSnapshot();
          return result.count;
        } : undefined}
        isOpen={settingsOpen}
        rows={rowsWithMeta}
        view={view}
        showWeekends={showWeekends}
        selectedFilterSummary={selectedFilterSummary}
        onClose={() => setSettingsOpen(false)}
        onShowWeekendsChange={setShowWeekends}
      />

      {actionMessage && (
        <div className="ops-calendar-toast">
          <CheckCircle2 size={16} /> {actionMessage}
        </div>
      )}
    </main>
  );
}

function CalendarNotificationsPanel({
  isOpen,
  rows,
  events,
  onClose,
}: {
  isOpen: boolean;
  rows: StayRowWithMeta[];
  events: OpsCalendarEvent[];
  onClose: () => void;
}) {
  const [dismissed, setDismissed] = useState<Set<string>>(new Set());
  const feedWarnings = rows
    .filter(({ row }) => !row.stay.isConfigured)
    .map(({ row, meta }) => ({
      id: `feed-${row.stay.id}`,
      type: 'alert' as const,
      title: 'Airbnb feed needs setup',
      body: `${meta.displayName} does not have an active iCal feed yet.`,
      date: '',
      color: meta.color,
    }));
  const eventNotifications = events
    .filter((event) => event.type === 'reservation' || event.type === 'block')
    .slice(0, 8)
    .map((event) => {
      const meta = rows.find(({ row }) => row.stay.id === event.itemId)?.meta;
      return {
        id: event.id,
        type: event.type === 'reservation' ? 'booking' as const : 'alert' as const,
        title: event.type === 'reservation' ? 'Reservation on calendar' : 'Blocked dates',
        body: `${meta?.displayName || event.itemName}: ${eventLabel(event)}`,
        date: event.rangeLabel,
        color: meta?.color || '#6750a4',
      };
    });
  const notifications = [...feedWarnings, ...eventNotifications].filter((item) => !dismissed.has(item.id));
  const unread = notifications.length;

  if (!isOpen) return null;

  return (
    <div className="calendar-drawer-backdrop" role="presentation" onClick={onClose}>
      <aside className="calendar-side-panel" role="dialog" aria-modal="true" aria-label="Calendar notifications" onClick={(event) => event.stopPropagation()}>
        <header>
          <div>
            <span><Bell size={17} /> Notifications</span>
            <h3>{unread} active alert{unread === 1 ? '' : 's'}</h3>
          </div>
          <button type="button" aria-label="Close notifications" onClick={onClose}><X size={18} /></button>
        </header>
        <div className="calendar-side-panel__body">
          {notifications.length === 0 ? (
            <article className="calendar-side-empty">
              <CheckCircle2 size={28} />
              <strong>All clear</strong>
              <p>No active calendar notifications for the current view.</p>
            </article>
          ) : (
            notifications.map((item) => (
              <article className={`calendar-notification calendar-notification--${item.type}`} key={item.id} style={{ '--room-color': item.color } as CSSProperties}>
                <i />
                <div>
                  <strong>{item.title}</strong>
                  <p>{item.body}</p>
                  {item.date && <small>{item.date}</small>}
                </div>
                <button type="button" aria-label={`Dismiss ${item.title}`} onClick={() => setDismissed((current) => new Set([...current, item.id]))}>
                  <X size={14} />
                </button>
              </article>
            ))
          )}
        </div>
      </aside>
    </div>
  );
}

type ImportFeed = (id: number, link: string) => Promise<number>;

function AirbnbCalendarControl({ row, meta, importFeed }: StayRowWithMeta & { importFeed?: ImportFeed }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [replace, setReplace] = useState(false);
  const connect = replace || !row.stay.isConfigured;
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!importFeed || busy) return;
    const input = event.currentTarget.querySelector('input');
    const link = input?.value.trim() || '';
    if (input) input.value = '';
    setBusy(true); setError(''); setMessage('');
    try {
      const count = await importFeed(row.stay.id, link);
      setMessage(`Imported ${count} unavailable date ${count === 1 ? 'range' : 'ranges'}.`);
      setReplace(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Calendar import failed.');
    } finally { setBusy(false); }
  }
  return <article className="calendar-airbnb">
    <strong>{meta.unitLabel}</strong>
    <p>{row.stay.isConfigured ? (row.stay.lastCheckedAt ? `Last imported ${new Date(row.stay.lastCheckedAt).toLocaleString()}` : 'Connected · not imported') : 'Not connected'}</p>
    {importFeed && <form onSubmit={submit}>
      {connect && <input aria-label={`Airbnb export URL for ${meta.unitLabel}`} type="password" autoComplete="off" required pattern="https://.+" placeholder="Airbnb .ics export link" maxLength={1000} disabled={busy} />}
      <button type="submit" disabled={busy}><RefreshCw size={15} />{busy ? 'Importing…' : connect ? 'Connect and import' : 'Refresh Airbnb'}</button>
      {row.stay.isConfigured && <button type="button" disabled={busy} onClick={() => setReplace(!replace)}>{replace ? 'Cancel' : 'Change link'}</button>}
    </form>}
    {error && <p role="alert">{error}</p>}
    {message && <p role="status">{message}</p>}
  </article>;
}

function CalendarSettingsPanel({ isOpen, rows, view, showWeekends, selectedFilterSummary, onClose, onShowWeekendsChange, importFeed, updating, updates }: {
  updating: boolean;
  updates: Map<number, string>;
  importFeed?: ImportFeed;
  isOpen: boolean; rows: StayRowWithMeta[]; view: OpsCalendarViewMode; showWeekends: boolean;
  selectedFilterSummary: string; onClose: () => void; onShowWeekendsChange: (value: boolean) => void;
}) {
  if (!isOpen) return null;
  return <div className="calendar-drawer-backdrop" onClick={onClose}>
    <aside className="calendar-settings-panel" role="dialog" aria-modal="true" aria-label="Calendar settings" onClick={(event) => event.stopPropagation()}>
      <header className="calendar-settings-panel__header"><h3>Calendar settings</h3><button type="button" aria-label="Close settings" onClick={onClose}><X /></button></header>
      <div className="calendar-settings-panel__content">
        <label className="calendar-settings-row"><span>Show weekends</span><input type="checkbox" checked={showWeekends} onChange={(event) => onShowWeekendsChange(event.target.checked)} /></label>
        <p>{viewLabels[view]} · {selectedFilterSummary}</p>
        <a className="calendar-settings-link" href="/ops/settings/">Open operational settings</a>
        <h4>Airbnb calendars</h4>
        {importFeed && <a href="https://www.airbnb.com/help/article/99" target="_blank" rel="noreferrer">Find your Airbnb export link</a>}
        {updating && <p role="status">Updating connected calendars…</p>}
        {rows.map(item => <div key={item.row.stay.id}>
          <AirbnbCalendarControl {...item} importFeed={updating ? undefined : importFeed} />
          {updates.has(item.row.stay.id) && <p role="status">{updates.get(item.row.stay.id)}</p>}
        </div>)}
      </div>
      <footer className="calendar-settings-panel__footer"><button type="button" onClick={onClose}>Done</button></footer>
    </aside>
  </div>;
}

function CalendarMatrix({
  rows,
  mode,
  showWeekends,
  focusDate,
  visibleDays,
  dragStart,
  dragEnd,
  onCellMouseDown,
  onCellEnter,
  onCellClick,
}: {
  rows: StayRowWithMeta[];
  mode: OpsCalendarViewMode;
  showWeekends: boolean;
  focusDate: string;
  visibleDays: OpsCalendarDay[];
  dragStart: GridCellPosition | null;
  dragEnd: GridCellPosition | null;
  onCellMouseDown: (event: MouseEvent<HTMLButtonElement>, rowIndex: number, colIndex: number) => void;
  onCellEnter: (rowIndex: number, colIndex: number) => void;
  onCellClick: (rowIndex: number, colIndex: number) => void;
}) {

  return (
    <section
      className={`calendar-booking-grid calendar-booking-grid--${mode}`}
      style={{ '--day-count': visibleDays.length } as CSSProperties}
    >
      <div className="calendar-booking-grid__corner">
        <MapPin size={20} />
        <span>Room / Date</span>
      </div>
      {visibleDays.map((day) => (
        <div
          className={[
            'calendar-booking-grid__date',
            day.isToday ? 'is-today' : '',
            day.inMonth ? '' : 'is-muted',
          ].filter(Boolean).join(' ')}
          key={`date-${day.date}`}
        >
          <span>{day.weekday}</span>
          <strong>{day.day}</strong>
        </div>
      ))}

      {rows.map(({ row, meta }, rowIndex) => {
        const days = daysForWeekendPreference(calendarRowDays(row, mode, focusDate), showWeekends);
        return (
          <div className="calendar-booking-grid__row" key={row.stay.id} style={{ display: 'contents' }}>
            <article
              className="calendar-booking-grid__stay"
                style={{ '--room-color': meta.color, '--room-bg': meta.bgColor, '--room-text': meta.textColor } as CSSProperties}
            >
              <span className="calendar-booking-grid__rail" />
              <div>
                <Building2 size={22} />
                <strong title={meta.displayName}><span className="calendar-stay-name">{meta.displayName}</span><span className="calendar-stay-unit">{meta.unitLabel}</span></strong>
                <small><Users size={15} /> {meta.capacityLabel}</small>
              </div>
            </article>
            {days.map((day, colIndex) => {
              const events = row.events.filter((event) => eventCoversDay(event, day.date));
              return (
                <CalendarMatrixCell
                  colIndex={colIndex}
                  day={day}
                  events={events}
                  key={`${row.stay.id}-${day.date}`}
                  meta={meta}
                  mode={mode}
                  rowIndex={rowIndex}
                  selected={selectedGridCoversCell(dragStart, dragEnd, rowIndex, colIndex)}
                  onEnter={onCellEnter}
                  onMouseDown={onCellMouseDown}
                  onClick={onCellClick}
                />
              );
            })}
          </div>
        );
      })}
    </section>
  );
}

function CalendarMatrixCell({
  day,
  events,
  selected,
  mode,
  meta,
  rowIndex,
  colIndex,
  onMouseDown,
  onEnter,
  onClick,
}: {
  day: OpsCalendarDay;
  events: OpsCalendarEvent[];
  selected: boolean;
  mode: OpsCalendarViewMode;
  meta: StayVisualMeta;
  rowIndex: number;
  colIndex: number;
  onMouseDown: (event: MouseEvent<HTMLButtonElement>, rowIndex: number, colIndex: number) => void;
  onEnter: (rowIndex: number, colIndex: number) => void;
  onClick: (rowIndex: number, colIndex: number) => void;
}) {
  const reservation = events.find((event) => event.type === 'reservation');
  const block = events.find((event) => event.type === 'block');
  const price = events.find((event) => event.type === 'price');
  const primaryEvent = reservation || block || price;

  return (
    <button
      className={[
        'calendar-booking-grid__cell',
        `calendar-booking-grid__cell--${mode}`,
        day.isToday ? 'is-today' : '',
        selected ? 'is-selected' : '',
        day.inMonth ? '' : 'is-muted',
        primaryEvent ? `has-${calendarEventTone(primaryEvent)}` : '',
      ].filter(Boolean).join(' ')}
      type="button"
      aria-label={`${meta.unitLabel}, ${fullDate(day.date)}, ${day.status}, ${day.priceDisplay || 'price not set'}`}
      onClick={() => onClick(rowIndex, colIndex)}
      onMouseDown={(event) => onMouseDown(event, rowIndex, colIndex)}
      onMouseEnter={() => onEnter(rowIndex, colIndex)}
      onMouseMove={() => onEnter(rowIndex, colIndex)}
      onPointerEnter={() => onEnter(rowIndex, colIndex)}
      onPointerMove={() => onEnter(rowIndex, colIndex)}
      style={{ '--room-color': meta.color, '--room-bg': meta.bgColor } as CSSProperties}
    >
      <strong className="calendar-booking-grid__mobile-date">{day.label}</strong>
      {primaryEvent ? (
        <span className={`calendar-booking-event calendar-booking-event--${calendarEventTone(primaryEvent)}`}>
          {primaryEvent.type === 'price' ? 'Rate' : primaryEvent.subtitle === 'Airbnb iCal' ? 'Airbnb' : eventLabel(primaryEvent)}
        </span>
      ) : (
        <span className="calendar-booking-available">Available</span>
      )}
      {day.priceDisplay && <em>{day.priceDisplay.replace(/\.00$/, '')}</em>}
      {events.length > 1 && <small>+{events.length - 1}</small>}
    </button>
  );
}

function CalendarDayDetailsModal({ rows, activeDay, initialRow, workspace, service, onChanged, onClose }: {
  rows: StayRowWithMeta[]; activeDay: OpsCalendarDay; initialRow: StayRowWithMeta; workspace: CalendarWorkspace;
  service: ReturnType<typeof CalendarWorkspaceFactory.create>; onChanged: () => Promise<void>; onClose: () => void;
}) {
  const [activeStayId, setActiveStayId] = useState(initialRow.row.stay.id);
  const current = rows.find(({ row }) => row.stay.id === activeStayId) || initialRow;
  const day = current.row.weeks.flat().find((value) => value.date === activeDay.date) || activeDay;
  return <div className="calendar-modal-backdrop" role="dialog" aria-modal="true" aria-label="Day details">
    <section className="calendar-day-modal">
      <header className="calendar-day-modal__header"><div><span>Day details</span><h2>{fullDate(day.date)}</h2></div><button type="button" aria-label="Close day details" onClick={onClose}><X /></button></header>
      <nav className="calendar-day-modal__tabs">{rows.map(({ row, meta }) => <button key={row.stay.id} type="button" className={row.stay.id === activeStayId ? 'is-active' : ''} onClick={() => setActiveStayId(row.stay.id)}>{meta.unitLabel}</button>)}</nav>
      <div className="calendar-day-modal__body">
        <div className="calendar-day-modal__stay-strip"><strong>{current.meta.displayName}</strong><span>{day.status === 'available' ? 'No blocking record in MLADIS' : day.status === 'booked' ? 'Reservation overlaps this night' : 'Dates blocked'}</span><b>{day.priceDisplay ? `${day.priceDisplay} / night` : 'Nightly price not set'}</b></div>
        <CalendarRangeActions key={current.row.stay.id} rows={[current]} initialRange={{ start: day.date, end: day.date }} workspace={workspace} service={service} onChanged={onChanged} />
      </div>
      <footer className="calendar-modal-footer"><button type="button" onClick={onClose}>Close</button></footer>
    </section>
  </div>;
}

function CalendarSelectionModal({ selectedRows, selectedDates, workspace, service, onChanged, onClose }: {
  selectedRows: StayRowWithMeta[]; selectedDates: OpsCalendarDay[]; workspace: CalendarWorkspace;
  service: ReturnType<typeof CalendarWorkspaceFactory.create>; onChanged: () => Promise<void>; onClose: () => void;
}) {
  return <div className="calendar-modal-backdrop" role="dialog" aria-modal="true" aria-label="Selected dates">
    <section className="calendar-selection-modal">
      <header className="calendar-selection-modal__header"><div><h2>Selected dates</h2></div><button type="button" aria-label="Close selected dates" onClick={onClose}><X /></button></header>
      <CalendarRangeActions rows={selectedRows} initialRange={{ start: selectedDates[0].date, end: selectedDates[selectedDates.length - 1].date }} workspace={workspace} service={service} onChanged={onChanged} />
    </section>
  </div>;
}

function CalendarRangeActions({ rows, initialRange, workspace, service, onChanged }: {
  rows: StayRowWithMeta[]; initialRange: CalendarRange; workspace: CalendarWorkspace;
  service: ReturnType<typeof CalendarWorkspaceFactory.create>; onChanged: () => Promise<void>;
}) {
  const [itemId, setItemId] = useState(rows[0].row.stay.id);
  const [range, setRange] = useState(initialRange);
  const [mode, setMode] = useState<'reservation' | 'block' | 'price'>('reservation');
  const [drafts, setDrafts] = useState<Record<string, { reason: string; notes: string; price: string }>>({});
  const draftKey = `${itemId}:${mode}`;
  const draft = drafts[draftKey] || { reason: '', notes: '', price: '' };
  const { reason, notes, price } = draft;
  function updateDraft(changes: Partial<typeof draft>) {
    setDrafts(previous => ({ ...previous, [draftKey]: { ...draft, ...changes } }));
    setError('');
    setMessage('');
  }
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const current = workspace.rowProjections().find(({ row }) => row.stay.id === itemId) || rows[0];
  const records = current.row.events.filter((event) => eventOverlapsRange(event, range));
  const outsideSnapshot = range.start < workspace.snapshot.visibleStart || range.end > workspace.snapshot.visibleEnd;
  useEffect(() => { setMessage(''); setError(''); }, [mode, itemId, range]);
  const permissions = workspace.snapshot.permissions;
  const allowed = mode === 'reservation' ? permissions.create_reservation : mode === 'block' ? permissions.add_block : permissions.add_price;
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (pending || !allowed || mode === 'reservation') return;
    setPending(true); setError(''); setMessage('');
    try {
      if (mode === 'block') await service.createCalendarBlock({ item: itemId, start_date: range.start, end_date: range.end, reason: reason.trim(), notes: notes.trim() });
      else if (mode === 'price') await service.createCalendarPrice({ item: itemId, start_date: range.start, end_date: range.end, nightly_price: price, label: reason.trim(), notes: notes.trim() });
      await onChanged();
      setMessage(mode === 'block' ? 'Dates blocked.' : 'Nightly price saved.');
    } catch (caught) { setError(caught instanceof Error ? caught.message : 'The change was not saved.'); }
    finally { setPending(false); }
  }
  async function remove(event: OpsCalendarEvent) {
    if (pending) return;
    setPending(true); setError(''); setMessage('');
    try {
      if (event.type === 'block') await service.deleteCalendarBlock(event.recordId);
      else if (event.type === 'price') await service.deleteCalendarPrice(event.recordId);
      await onChanged(); setMessage('Calendar record removed.');
    } catch (caught) { setError(caught instanceof Error ? caught.message : 'The record was not removed.'); }
    finally { setPending(false); }
  }
  return <section className="calendar-range-actions">
    {rows.length > 1 && <label>Property<select aria-label="Selected property" value={itemId} disabled={pending} onChange={(event) => setItemId(Number(event.target.value))}>{rows.map(({ row, meta }) => <option key={row.stay.id} value={row.stay.id}>{meta.displayName}</option>)}</select></label>}
    {rows.length === 1 && <strong>{current.meta.displayName}</strong>}
    <div className="calendar-action-tabs" aria-label="Date actions">
      <button type="button" aria-pressed={mode === 'reservation'} disabled={pending} onClick={() => setMode('reservation')}><CalendarDays size={16} /> Reservation</button>
      <button type="button" aria-pressed={mode === 'block'} disabled={pending} onClick={() => setMode('block')}><Shield size={16} /> Block dates</button>
      <button type="button" aria-pressed={mode === 'price'} disabled={pending} onClick={() => setMode('price')}><DollarSign size={16} /> Nightly price</button>
    </div>
    <form onSubmit={submit}>
      <div className="calendar-range-dates">
        <label>First night<input aria-label="First night" type="date" required value={range.start} disabled={pending} onChange={(event) => setRange({ ...range, start: event.target.value })} /></label>
        <label>Last night<input aria-label="Last night" type="date" required min={range.start} value={range.end} disabled={pending} onChange={(event) => setRange({ ...range, end: event.target.value })} /></label>
      </div>
      {mode === 'reservation' ? <>
        <p>A reservation request does not charge or authorize payment. Availability is checked again when the request is submitted.</p>
        {allowed && range.start && range.end >= range.start && <a className="calendar-reservation-link" href={reservationEntryUrl(itemId, range)}>Continue to reservation <ChevronRight size={16} /></a>}
      </> : <>
        {mode === 'price' && <label>Nightly price<input aria-label="Nightly price" type="number" min="0.01" step="0.01" required value={price} disabled={pending} onChange={(event) => updateDraft({ price: event.target.value })} /></label>}
        <label>{mode === 'block' ? 'Reason' : 'Label'}<input aria-label={mode === 'block' ? 'Block reason' : 'Price label'} required={mode === 'block'} maxLength={120} value={reason} disabled={pending} onChange={(event) => updateDraft({ reason: event.target.value })} /></label>
        <label>Notes<textarea aria-label="Calendar notes" value={notes} disabled={pending} onChange={(event) => updateDraft({ notes: event.target.value })} /></label>
        <button type="submit" disabled={pending || !allowed}>{pending ? 'Saving...' : mode === 'block' ? 'Save block' : 'Save nightly price'}</button>
      </>}
      {!allowed && <p role="status">Your account does not have permission for this action.</p>}
      {error && <p role="alert">{error}</p>}{message && <p role="status">{message}</p>}
    </form>
    <div className="calendar-range-records"><h3>Records for these nights</h3>
      {outsideSnapshot ? <p>Only records in the loaded calendar period are shown.</p> : !records.length && <p>No reservation, block or price override recorded.</p>}
      {records.map((event) => <article key={event.id}>
        <div><strong>{event.title}</strong><span>{event.itemName} · {event.rangeLabel}</span><small>{event.type === 'price' ? event.amount : event.subtitle}</small></div>
        {event.type === 'reservation' ? <a href={`/ops/reservations/?selected=direct-${event.recordId}`}>Open reservation</a> : ((event.type === 'block' && event.subtitle !== 'Airbnb iCal' && permissions.delete_block) || (event.type === 'price' && permissions.delete_price)) && <button type="button" disabled={pending} aria-label={`Remove ${event.type} ${event.title}`} onClick={() => void remove(event)}>Remove</button>}
      </article>)}
    </div>
  </section>;
}

function eventOverlapsRange(event: OpsCalendarEvent, range: CalendarRange) {
  return event.start <= range.end && (event.type === 'reservation' ? event.end > range.start : event.end >= range.start);
}
