import { useEffect, useState } from 'react';
import { ArrowUpRight, History, RotateCcw, Save } from 'lucide-react';
import type { BookingUpdate, OpsSettingsSnapshot } from '../../domain/models';
import './booking-defaults.css';

export function BookingDefaults({snapshot, onSave}: {
  snapshot: OpsSettingsSnapshot;
  onSave: (data: BookingUpdate) => Promise<void>;
}) {
  const {profile} = snapshot;
  const {booking} = profile;
  const [stay, choose] = useState(booking.featured);
  const [notify, toggle] = useState(booking.notify);
  const [busy, saving] = useState(false);
  const [message, feedback] = useState('');
  const [error, fail] = useState('');
  const dirty = stay !== booking.featured || notify !== booking.notify;
  const disabled = !profile.editable || busy;
  const policy = booking.policy;
  const links = booking.urls;
  function clear() { feedback(''); fail(''); }
  useEffect(() => {
    if (!dirty) return;
    const unload = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = true; };
    window.addEventListener('beforeunload', unload);
    return () => window.removeEventListener('beforeunload', unload);
  }, [dirty]);
  return <form className="settings-v4-layout booking-defaults" aria-busy={busy} data-dirty={dirty} onSubmit={async event => {
    event.preventDefault();
    if (!dirty || disabled) return;
    clear(); saving(true);
    try {
      await onSave({section:'booking',revision:profile.revision, homepage_featured_stay:stay, request_notifications_email:String(notify)});
      feedback('Booking defaults saved.');
    } catch (reason) { fail(reason instanceof Error ? reason.message : 'Unable to save.'); }
    finally { saving(false); }
  }}>
    <div className="settings-v4-main settings-v4-main--booking">
      <section className="settings-v4-panel"><h2>Default Stay Rules</h2>
        <label className="settings-v4-field"><span>Homepage and booking form</span>
          <div className="settings-v4-control"><select value={stay} disabled={disabled} onChange={e=>{choose(e.target.value);clear();}}>
            <option value="">Automatic</option>
            {stay && !booking.stays.some(s=>s.id===stay) && <option disabled value={stay}>Unavailable listing</option>}
            {booking.stays.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}
          </select></div>
        </label>
        <span>Minimum stay: one night</span>
        <span>Same-day requests subject to availability</span>
      </section>
      <section className="settings-v4-panel"><h2>Check-in / Check-out</h2>
        <p>{booking.rules.split('\n').find(line=>/check.in/i.test(line)) || 'See the current property rules.'}</p>
        <a href={links['property-rules']} target="_blank" rel="noopener">Property rules <ArrowUpRight size={14}/></a>
      </section>
      <section className="settings-v4-panel"><h2>Deposit Defaults</h2>
        <strong>{booking.deposit}</strong><p>Configured damage hold. No charge or authorization at inquiry.</p>
        <a href={links['damage-deposit-terms']} target="_blank" rel="noopener">Damage terms <ArrowUpRight size={14}/></a>
      </section>
      <section className="settings-v4-panel"><h2>Cancellation Policy</h2>
        <strong>{policy?.name || 'No active policy'}</strong>
        {policy && <p>{policy.allowed ? 'Guest cancellation cutoff: ' + policy.hours + ' hours before the start of the arrival date.' : 'Guest cancellation disabled.'}</p>}
        {booking.policyUrl && <a href={booking.policyUrl} target="_blank" rel="noopener">Manage policies <ArrowUpRight size={14}/></a>}
      </section>
      <section className="settings-v4-panel"><h2>Instant Booking</h2>
        <strong>Staff review required</strong><p>New inquiries do not reserve inventory. Confirmation checks availability again.</p>
        <a href={links['ops-reservations']} target="_blank" rel="noopener">Reservations <ArrowUpRight size={14}/></a>
      </section>
      <section className="settings-v4-panel"><h2>Booking Source Defaults</h2>
        <strong>Direct website</strong><p>Attribution follows the incoming campaign and visitor consent.</p>
        <a href="/" target="_blank" rel="noopener">Open booking site <ArrowUpRight size={14}/></a>
      </section>
      <section className="settings-v4-panel"><h2>Guest Capacity Rules</h2>
        {booking.stays.map(s=><div key={s.id} className="profile-line">{s.name}<strong>{s.capacity} guests</strong></div>)}
        {!booking.stays.length && <span>No featured stays</span>}
        <a href={links['ops-properties']} target="_blank" rel="noopener">Properties <ArrowUpRight size={14}/></a>
      </section>
      <section className="settings-v4-panel"><h2>Cleaning &amp; Buffer</h2>
        <strong>{booking.blocks} current or upcoming blocks</strong><p>Blocks include all reasons. No automatic cleaning buffer.</p>
        <a href={links['calendar-ops']} target="_blank" rel="noopener">Manage blocks <ArrowUpRight size={14}/></a>
      </section>
      <section className="settings-v4-panel"><h2>Seasonal Rules</h2>
        <strong>{booking.overrides} current or upcoming price overrides</strong><p>Calendar adjustments are not final guest quotes.</p>
        <a href={links['calendar-ops']} target="_blank" rel="noopener">Calendar prices <ArrowUpRight size={14}/></a>
      </section>
      <section className="settings-v4-panel"><h2>Reservation Workflow</h2>
        <label className="profile-line">Email staff and guest on new requests
          <input type="checkbox" role="switch" checked={notify} disabled={disabled} onChange={e=>{toggle(e.target.checked);clear();}}/>
        </label>
      </section>
      <section className="settings-v4-panel booking-summary"><h2>Active Booking Policies Summary</h2>
        <div className="profile-line">Default stay<strong>{booking.effective || 'None'}</strong></div>
        <div className="profile-line">Request emails<strong>{booking.notify ? 'Email enabled' : 'Email disabled'}</strong></div>
        <div className="profile-line">Currency<strong>{booking.currency}</strong></div>
      </section>
    </div>
    <aside className="settings-v4-side">
      <section className="settings-v4-side-card"><h2>Booking Defaults</h2>
        <span role="status">{message || (!profile.editable ? 'Read only' : dirty ? 'Unsaved changes' : 'Saved settings')}</span>
        {error && <span role="alert">{error}</span>}
        {profile.editable && <div className="brand-actions">
          <button type="submit" disabled={!dirty || busy} className="settings-v4-save-button"><Save size={14}/>Save changes</button>
          <button type="button" disabled={!dirty || busy} className="settings-v4-ghost-button" onClick={()=>{
            choose(booking.featured); toggle(booking.notify); clear();
          }}><RotateCcw size={14}/>Discard</button>
        </div>}
      </section>
      <section className="settings-v4-side-card"><h2>Environment</h2>
        {snapshot.sections.find(s=>s.id==='providers')?.fields.map(f=><div className="profile-line" key={f.key}>{f.label}<strong>{f.value?'Configured':'Not set'}</strong></div>)}
      </section>
      <section className="settings-v4-side-card"><h2>Last updated</h2><time>{new Date(profile.revision).toLocaleString()}</time>
        {profile.editable && <a href={profile.history} target="_blank" rel="noopener"><History size={14}/>Change history</a>}
      </section>
    </aside>
  </form>;
}
