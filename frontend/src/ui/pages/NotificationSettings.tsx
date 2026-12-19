import { useEffect, useState } from 'react';
import { Bell, History, Mail, MessageCircle, Monitor, RotateCcw, Save, Smartphone } from 'lucide-react';
import type { NotificationUpdate, OpsSettingsSnapshot } from '../../domain/models';
import './notification-settings.css';

export function NotificationSettings({snapshot, onSave}: {
  snapshot: OpsSettingsSnapshot;
  onSave: (data: NotificationUpdate) => Promise<void>;
}) {
  const {profile} = snapshot;
  const {booking, notifications} = profile;
  const [enabled, toggle] = useState(booking.notify);
  const [busy, saving] = useState(false);
  const [message, feedback] = useState('');
  const [error, fail] = useState('');
  const dirty = enabled !== booking.notify;
  const edit = (value: boolean) => { toggle(value); feedback(''); fail(''); };
  useEffect(() => {
    if (!dirty) return;
    const unload = (e: BeforeUnloadEvent) => { e.preventDefault(); e.returnValue = true; };
    window.addEventListener('beforeunload', unload);
    return () => window.removeEventListener('beforeunload', unload);
  }, [dirty]);

  return <form className="settings-v4-layout booking-defaults notification-settings" data-dirty={dirty}
    aria-busy={busy} onSubmit={async e=>{
      e.preventDefault();
      if (!dirty || busy || !profile.editable) return;
      saving(true); fail('');
      try {
        await onSave({section:'notifications', revision:profile.revision, request_notifications_email:String(enabled)});
        feedback('Notification settings saved.');
      } catch (reason) { fail(reason instanceof Error ? reason.message : 'Unable to save.'); }
      finally { saving(false); }
    }}>
    <div className="settings-v4-main settings-v4-main--notifications">
      <section className="settings-v4-panel notification-channels">
        <h2>Notification Channels</h2>
        <div className="notification-options">
          <div>
            <label className="profile-line"><Mail size={16}/> Email
              <input type="checkbox" role="switch" checked={enabled} disabled={!profile.editable || busy}
                onChange={e=>edit(e.target.checked)}/>
            </label>
            <p>{enabled ? 'Staff alert and guest acknowledgment for new requests.' : 'Both staff and guest request emails are off.'}</p>
          </div>
          <div><strong><Smartphone size={16}/> SMS</strong><span>No provider connected</span></div>
          <div><strong><Bell size={16}/> Push</strong><span>Not available</span></div>
          <div><strong><MessageCircle size={16}/> WhatsApp</strong><span>No provider connected</span></div>
        </div>
        <p>Booking Defaults uses this same email setting. Payment receipts and quote emails are separate.</p>
        {!notifications.staffCount && <span role="alert">No staff recipients configured. Neither request email can be sent.</span>}
      </section>
      <section className="settings-v4-panel"><h2>Notification Recipients</h2>
        <div className="profile-line">Staff addresses<strong>{notifications.staffCount}</strong></div>
        <div className="profile-line">Guest<strong>Request email</strong></div>
        <a href={booking.urls['ops-reservations']}><Monitor size={15}/>Reservation inbox</a>
      </section>
      <section className="settings-v4-panel"><h2>Delivery Status</h2>
        <p>Requests created in the last 7 days</p>
        {notifications.outcomes.map(row=><div className="profile-line" key={row.label}>{row.label}<strong>{row.count}</strong></div>)}
        <small>Sent is the recorded mail status, not proof of inbox delivery. Pending includes disabled emails.</small>
      </section>
      <section className="settings-v4-panel"><h2>Recent Activity</h2>
        {notifications.recent.map((item,index)=><div className="profile-line" key={index}>
          <time dateTime={item.created}>{new Date(item.created).toLocaleString()}</time><strong>{item.status}</strong>
        </div>)}
        {!notifications.recent.length && <span>No requests in the last 7 days.</span>}
      </section>
    </div>
    <aside className="settings-v4-side">
      <section className="settings-v4-side-card"><h2>Notifications</h2>
        <span role="status">{message || (!profile.editable ? 'Read only' : dirty ? 'Unsaved changes' : 'Saved settings')}</span>
        {error && <span role="alert">{error}</span>}
        {profile.editable && <div className="brand-actions">
          <button type="submit" disabled={!dirty || busy} className="settings-v4-save-button"><Save size={14}/>Save changes</button>
          <button type="button" disabled={!dirty || busy} className="settings-v4-ghost-button" onClick={()=>edit(booking.notify)}><RotateCcw size={14}/>Discard</button>
        </div>}
      </section>
      <section className="settings-v4-side-card"><h2>Environment</h2>
        <div className="profile-line">Email backend<strong>{notifications.transport}</strong></div>
        <div className="profile-line">Request emails<strong>{booking.notify ? 'Enabled' : 'Disabled'}</strong></div>
        <span>Configuration only. No email sent.</span>
      </section>
      <section className="settings-v4-side-card"><h2>Recent Changes</h2>
        <span>Settings updated {new Date(profile.revision).toLocaleString()}</span>
        {profile.editable && <a href={profile.history}><History size={14}/>Change history</a>}
      </section>
    </aside>
  </form>;
}
