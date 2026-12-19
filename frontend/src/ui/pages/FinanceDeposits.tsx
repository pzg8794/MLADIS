import { useEffect, useState } from 'react';
import { Download, History, RotateCcw, Save } from 'lucide-react';
import type { FinanceSummary, FinanceUpdate, OpsSettingsSnapshot } from '../../domain/models';
import type { SettingsService } from '../../application/SettingsService';

export function FinanceDeposits({snapshot, service, onSave}: {
  snapshot: OpsSettingsSnapshot;
  service: SettingsService;
  onSave: (update: FinanceUpdate) => Promise<void>;
}) {
  const {profile} = snapshot;
  const {booking, finance} = profile;
  const [amount, change] = useState(finance.amount);
  const [busy, saving] = useState(false);
  const [message, feedback] = useState('');
  const [error, fail] = useState('');
  const [period, select] = useState('month');
  const [summary, show] = useState<FinanceSummary>();
  const [unavailable, warn] = useState(false);
  const [attempt, retry] = useState(0);
  const dirty = amount !== finance.amount;
  const policy = booking.policy;
  const providers = snapshot.sections.find(s=>s.id==='providers')?.fields.filter(f=>['stripe','paypal'].includes(f.key));

  useEffect(() => {
    let active = true;
    warn(false); show(undefined);
    service.finance(period).then(data=>{if (active) show(data);},()=>{if (active) warn(true);});
    return ()=>{active=false;};
  }, [period, service, attempt]);
  useEffect(() => {
    if (!dirty) return;
    const unload = (e: BeforeUnloadEvent) => { e.preventDefault(); e.returnValue = true; };
    window.addEventListener('beforeunload', unload);
    return () => window.removeEventListener('beforeunload', unload);
  }, [dirty]);
  function edit(value: string) { change(value); feedback(''); fail(''); }

  return <form className="settings-v4-layout booking-defaults finance-settings" aria-busy={busy} data-dirty={dirty}
    onSubmit={async event=>{
      event.preventDefault();
      if (!finance.editable || busy || !dirty) return;
      saving(true); fail('');
      try {
        await onSave({section:'finance', revision:profile.revision, amount});
        change(Number(amount).toFixed(2)); feedback('Deposit default saved.');
      } catch (reason) {fail(reason instanceof Error ? reason.message : 'Unable to save.');}
      finally {saving(false);}
    }}>
    <div className="settings-v4-main settings-v4-main--finance">
      <section className="settings-v4-panel"><h2>Deposit Policy Defaults</h2>
        <label className="settings-v4-field"><span>Fixed deposit ({booking.currency})</span>
          <div className="settings-v4-control"><input type="number" required min="0.01" max="999999.99"
            step="0.01" disabled={!finance.editable || busy} value={amount} onChange={e=>edit(e.target.value)} /></div>
        </label>
        <p>New quotes only. Issued quotes and existing holds keep their amounts.</p>
        <a href={booking.urls['damage-deposit-terms']} target="_blank" rel="noopener">Damage terms</a>
      </section>
      <section className="settings-v4-panel booking-summary"><h2>Payment Providers</h2>
        {providers?.map(f=><div className="profile-line" key={f.key}>{f.label}<strong>{f.value}</strong></div>)}
        <p>Configuration only. No live payment checks.</p>
        <a href="/ops/payments/">View payments</a>
      </section>
      <section className="settings-v4-panel"><h2>Currency &amp; Tax Defaults</h2>
        <strong>{booking.currency}</strong><p>Quotes use the configured currency. No separate tax rate set here.</p>
      </section>
      <section className="settings-v4-panel"><h2>Refund &amp; Cancellation Rules</h2>
        <strong>{policy?.name || 'No active policy'}</strong>
        {policy && <p>{policy.allowed ? 'Guest cutoff: '+policy.hours+' hours before arrival day.' : 'Guest cancellation disabled.'}</p>}
        {booking.policyUrl && <a href={booking.policyUrl}>Manage policies</a>}
      </section>
      <section className="settings-v4-panel"><h2>Payout Schedule</h2>
        <p>Airbnb manages the schedule. Only settled records appear in earnings.</p>
        {snapshot.adminUrls.payouts ? <a href={snapshot.adminUrls.payouts}>Airbnb payouts</a> : <span>Owner access required</span>}
      </section>
      <section className="settings-v4-panel"><h2>Authorization Hold Duration</h2>
        <p>No hold at inquiry. Review recorded authorizations and releases separately from collections.</p>
        <a href={booking.urls['ops-deposits']}>Review deposits</a>
      </section>
      <section className="settings-v4-panel"><h2>Invoices &amp; Documents</h2>
        <a href="/ops/payments/">Payment records</a>
        <a href={booking.urls['property-rules']} target="_blank" rel="noopener">Guest rules</a>
      </section>
      <section className="settings-v4-panel"><h2>Fees &amp; Surcharges</h2>
        <p>Review stay prices and extra guests before quoting.</p>
        <a href={booking.urls['calendar-ops']}>Pricing calendar</a>
      </section>
      <section className="settings-v4-panel"><h2>Transaction Export</h2>
        <label className="settings-v4-field"><span>Reporting period</span>
          <div className="settings-v4-control"><select value={period} onChange={e=>select(e.target.value)}>
            <option value="month">This month</option><option value="quarter">This quarter</option><option value="year">This year</option>
          </select></div>
        </label>
        {summary && <a href={'/api/ops/settings/?finance='+period+'&download=csv'} download><Download size={15}/>Direct transactions CSV</a>}
      </section>
      <section className="settings-v4-panel booking-summary" aria-live="polite"><h2>Finance Summary</h2>
        {summary ? <>
          <span>{summary.start} to {summary.end} · {summary.count} direct records</span>
          {summary.cards.map(card=><div key={card.label} className="profile-line">{card.label}<strong>{card.value}</strong></div>)}
          {summary.payout && <div className="profile-line">Airbnb paid as of {summary.asOf}<strong>{summary.payout}</strong></div>}
        </> : unavailable ? <button type="button" onClick={()=>retry(attempt+1)}>Retry summary</button> : 'Loading records…'}
      </section>
    </div>
    <aside className="settings-v4-side">
      <section className="settings-v4-side-card"><h2>Finance &amp; Deposits</h2>
        <span role="status">{message || (!finance.editable ? 'Read only' : dirty ? 'Unsaved changes' : 'Saved settings')}</span>
        {error && <span role="alert">{error}</span>}
        {finance.editable && <div className="brand-actions">
          <button type="submit" disabled={!dirty||busy} className="settings-v4-save-button"><Save size={14}/>Save changes</button>
          <button type="button" disabled={!dirty||busy} className="settings-v4-ghost-button" onClick={()=>edit(finance.amount)}><RotateCcw size={14}/>Discard</button>
        </div>}
      </section>
      <section className="settings-v4-side-card"><h2>Finance at a Glance</h2>
        <div className="profile-line">Deposit<strong>{booking.deposit}</strong></div>
        <div className="profile-line">Currency<strong>{booking.currency}</strong></div>
        <a href="/ops/reports/">Reports</a>
      </section>
      <section className="settings-v4-side-card"><h2>Recent Changes</h2>
        <span>Settings updated {new Date(profile.revision).toLocaleString()}</span>
        {profile.editable && <a href={profile.history}><History size={14}/>Change history</a>}
      </section>
    </aside>
  </form>;
}
