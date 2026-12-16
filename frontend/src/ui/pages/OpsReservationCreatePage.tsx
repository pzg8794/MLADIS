import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { AlertCircle, ArrowLeft, CalendarDays, ChevronDown, ClipboardList, House, Info, Save, ShieldCheck } from 'lucide-react';
import { OpsReservationEntryFactory } from '../../application/OpsReservationEntryFactory';
import { ReservationEntryDraft, type EntryAvailability, type ReservationEntryField } from '../../domain/reservationEntry';
import './ops-reservation-entry.css';

const AUTOCOMPLETE: Partial<Record<ReservationEntryField, string>> = { guest_name: 'name', email: 'email', phone: 'tel' };

function FormSection({ number, title, children }: { number: string; title: string; children: ReactNode }) {
  return <fieldset className="ops-entry-section"><legend><span>{number}</span>{title}</legend>{children}</fieldset>;
}

export function OpsReservationCreatePage() {
  const service = useMemo(() => OpsReservationEntryFactory.create(), []);
  const initial = useMemo(() => {
    try { return { draft: service.load(), error: '' }; }
    catch (error) { return { draft: null, error: error instanceof Error ? error.message : 'Could not load the form.' }; }
  }, [service]);
  const [draft, setDraft] = useState<ReservationEntryDraft | null>(initial.draft);
  const [submitting, setSubmitting] = useState(false);
  const [checking, setChecking] = useState(false);
  const [availability, setAvailability] = useState<EntryAvailability | null>(null);
  const [availabilityError, setAvailabilityError] = useState('');
  const errorSummary = useRef<HTMLDivElement>(null);
  const availabilitySequence = useRef(0);

  useEffect(() => { if (initial.draft?.hasErrors) errorSummary.current?.focus(); }, [initial]);
  useEffect(() => {
    const reset = () => setSubmitting(false);
    window.addEventListener('pageshow', reset);
    return () => window.removeEventListener('pageshow', reset);
  }, []);

  if (!draft) return <main className="dashboard-content"><p role="alert">{initial.error}</p><button type="button" onClick={() => window.location.reload()}>Reload form</button></main>;

  const property = draft.property;
  const fields = draft.payload.fields;
  function update(name: ReservationEntryField, value: string | boolean) {
    setDraft((current) => current?.withValue(name, value) ?? null);
    if (['item', 'check_in', 'check_out', 'guests'].includes(name)) {
      availabilitySequence.current += 1;
      setAvailability(null);
      setAvailabilityError('');
      setChecking(false);
    }
  }

  async function checkDates() {
    if (!draft) return;
    const sequence = ++availabilitySequence.current;
    setChecking(true);
    setAvailabilityError('');
    setAvailability(null);
    try {
      const result = await service.checkAvailability(draft);
      if (sequence === availabilitySequence.current) setAvailability(result);
    } catch (error) {
      if (sequence === availabilitySequence.current) setAvailabilityError(error instanceof Error ? error.message : 'Could not check dates.');
    } finally {
      if (sequence === availabilitySequence.current) setChecking(false);
    }
  }

  function field(name: ReservationEntryField, type = 'text', optional = false) {
    const state = fields[name];
    return <label className={`ops-entry-field${name === 'guest_name' ? ' ops-entry-wide' : ''}`} htmlFor={`id_${name}`}>
      <span>{state.label}{state.required && <b className="ops-entry-required"> *</b>}</span>
      {optional && <small className="ops-entry-optional">Optional</small>}
      <input id={`id_${name}`} name={name} type={type} value={draft!.value(name)}
        required={state.required} maxLength={state.max_length ?? undefined}
        min={type === 'date' ? draft!.payload.min_date : name === 'guests' ? 1 : undefined}
        max={name === 'guests' ? property?.max_guests : undefined}
        autoComplete={AUTOCOMPLETE[name] ?? 'off'}
        aria-invalid={state.errors.length > 0 || undefined}
        aria-describedby={state.errors.length ? `${name}-error` : name === 'guests' ? 'ops-entry-capacity' : undefined}
        onChange={(event) => update(name, event.target.value)} />
      {name === 'guests' && <small id="ops-entry-capacity" className="ops-entry-hint">{property ? `Up to ${property.max_guests} guests` : 'Choose a property'}</small>}
      {state.errors.length > 0 && <span className="ops-entry-field-error" id={`${name}-error`}>{state.errors.join(' ')}</span>}
    </label>;
  }

  return <main className="dashboard-content ops-entry-page">
    <a className="ops-entry-back" href={draft.payload.cancel_url}><ArrowLeft size={16} />Reservations</a>
    <header className="ops-entry-heading"><div><h1>New reservation</h1><p>Add the guest and requested stay. Review and confirmation come next.</p></div><span className="ops-entry-badge">New request</span></header>
    <div className="ops-entry-workspace" role="region" aria-label="New reservation form and summary" tabIndex={0}>
      <form method="post" action={draft.payload.submit_url} className="ops-entry-form" noValidate onSubmit={(event) => {
        if (submitting) { event.preventDefault(); return; }
        setSubmitting(true);
      }}>
        <input type="hidden" name="csrfmiddlewaretoken" value={document.querySelector<HTMLMetaElement>('meta[name="csrf-token"]')?.content ?? ''} />
        {draft.hasErrors && <div className="ops-entry-error-summary" role="alert" ref={errorSummary} tabIndex={-1}>
          <strong>Check the highlighted fields.</strong>
          {draft.payload.errors.map((error) => <p key={error}>{error}</p>)}
          {Object.entries(fields).filter(([, value]) => value.errors.length).map(([name, value]) => <a href={`#id_${name}`} key={name}>{value.label}: {value.errors.join(' ')}</a>)}
        </div>}
        <FormSection number="01" title="Guest details"><div className="ops-entry-fields">
          {field('guest_name')}{field('email', 'email')}{field('phone', 'tel', true)}
        </div></FormSection>
        <FormSection number="02" title="Stay details"><div className="ops-entry-fields">
          <label className="ops-entry-field ops-entry-wide" htmlFor="id_item"><span>{fields.item.label}<b className="ops-entry-required"> *</b></span>
            <select id="id_item" name="item" value={draft.value('item')} required aria-invalid={fields.item.errors.length > 0 || undefined}
              aria-describedby={fields.item.errors.length ? 'item-error' : undefined} onChange={(event) => update('item', event.target.value)}>
              <option value="">Choose a property</option>{draft.payload.properties.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
            {fields.item.errors.length > 0 && <span className="ops-entry-field-error" id="item-error">{fields.item.errors.join(' ')}</span>}
          </label>
          {field('check_in', 'date')}{field('check_out', 'date')}{field('guests', 'number')}{field('coupon_code', 'text', true)}
        </div>
          <div className="ops-entry-availability" role="status"><CalendarDays size={18} /><div>
            <strong>{checking ? 'Checking dates...' : availability?.availability_status === 'unavailable' ? 'Dates unavailable' : availability ? 'Calendar confirmation required' : 'Availability not checked'}</strong>
            <span>{availability?.message ?? 'Dates are not reserved by a new request.'}</span>
          </div><button type="button" className="ops-entry-secondary ops-entry-compact" onClick={checkDates} disabled={checking || submitting}>Check dates</button></div>
          {availabilityError && <p className="ops-entry-field-error" role="alert">{availabilityError}</p>}
        </FormSection>
        <FormSection number="03" title="Request notes">
          <label className="ops-entry-field" htmlFor="id_message"><span>Guest request</span><small className="ops-entry-optional">Optional</small>
            <textarea id="id_message" name="message" rows={3} value={draft.value('message')} onChange={(event) => update('message', event.target.value)}
              aria-invalid={fields.message.errors.length > 0 || undefined} aria-describedby={fields.message.errors.length ? 'message-error' : undefined}
              placeholder="Arrival plans, questions or details provided by the guest" />
            <small className="ops-entry-hint">This text belongs to the reservation request.</small>
            {fields.message.errors.length > 0 && <span id="message-error" className="ops-entry-field-error">{fields.message.errors.join(' ')}</span>}
          </label>
          {fields.is_admin_test && <details className="ops-entry-testing"><summary>Testing options<ChevronDown size={15} /></summary>
            <label className="ops-entry-checkbox"><input type="checkbox" name="is_admin_test" id="id_is_admin_test" checked={Boolean(fields.is_admin_test.value)} onChange={(event) => update('is_admin_test', event.target.checked)} />
              <span>Admin test reservation<small>Excluded from real availability and business reporting.</small></span></label>
          </details>}
        </FormSection>
        <footer className="ops-entry-footer"><a className="ops-entry-secondary" href={draft.payload.cancel_url}>Cancel</a><button type="submit" className="ops-entry-primary" disabled={submitting || !draft.payload.properties.length}><Save size={16} />{submitting ? 'Creating request...' : 'Create request'}</button></footer>
      </form>
      <aside className="ops-entry-summary-column" aria-label="Request summary">
        <section className="ops-entry-summary"><header><h2>Request summary</h2><span>Not confirmed</span></header>
          <div className="ops-entry-property"><span><House size={21} /></span><div><strong>{property?.name || 'Choose a property'}</strong>
            {property && <small>{property.bedrooms ? `${property.bedrooms} bedrooms / ` : ''}up to {property.max_guests} guests</small>}
            {property?.location && <small>{property.location}</small>}</div></div>
          <dl className="ops-entry-stay-summary"><div><dt>Check-in</dt><dd>{draft.dateLabel('check_in')}</dd></div><div><dt>Check-out</dt><dd>{draft.dateLabel('check_out')}</dd></div><div><dt>Stay length</dt><dd>{draft.dates.nightsLabel}</dd></div><div><dt>Guests</dt><dd>{draft.value('guests') || 'Not entered'}</dd></div></dl>
          <div className="ops-entry-quote"><ClipboardList size={18} /><div><strong>Quote not issued</strong><p>Reviewed pricing and terms are provided separately. No amount is due at inquiry.</p></div></div>
          <dl className="ops-entry-payment-summary"><div><dt>Payment</dt><dd>Not initiated</dd></div><div><dt>Deposit hold</dt><dd>Not initiated</dd></div><div><dt>Guest notification</dt><dd>Not sent</dd></div></dl>
          <div className="ops-entry-footnote"><ShieldCheck size={16} /><span>Creating a request does not charge, authorize or confirm a booking.</span></div>
        </section>
        <div className="ops-entry-next"><Info size={16} /><div><strong>Next: review the request</strong><p>Return to Reservations to review availability and the guest's request before confirming.</p></div></div>
        {!draft.payload.properties.length && <p role="alert"><AlertCircle size={16} />No active stay properties are available for reservation entry.</p>}
      </aside>
    </div>
  </main>;
}
