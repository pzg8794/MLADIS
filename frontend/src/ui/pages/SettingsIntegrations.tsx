import { useState } from 'react';
import { RefreshCw } from 'lucide-react';
import type { OpsSettingsSnapshot } from '../../domain/models';
import type { SettingsService } from '../../application/SettingsService';

export function SettingsIntegrations({initial,service}: {initial:OpsSettingsSnapshot;service:SettingsService}) {
  const [snapshot,set] = useState(initial);
  const [busy,lock] = useState(false);
  const [error,fail] = useState(false);
  const [checked,mark] = useState(false);
  const {integrations,booking} = snapshot.profile;
  const links = snapshot.adminUrls;
  async function refresh() {
    lock(true);fail(false);mark(false);
    try {
      const next = await service.loadWorkspace();
      if (next.snapshot) { set(next.snapshot);mark(true); }
      else fail(true);
    } finally {lock(false);}
  }
  return <div className="settings-v4-layout booking-defaults integration-settings" aria-busy={busy}>
    <div className="settings-v4-main">
      <section className="settings-v4-panel">
        <h2>Calendar feeds</h2>
        <div className="profile-line">Active Airbnb URLs<strong>{integrations.airbnb}</strong></div>
        <div className="profile-line">Google calendars named<strong>{integrations.google}</strong></div>
        <div className="profile-line">Latest feed check<strong>{integrations.lastCheck ?
          new Date(integrations.lastCheck).toLocaleString() : 'None recorded'}</strong></div>
        <a href={booking.urls['calendar-ops']}>Open calendar</a>
        {links.feeds && <a href={links.feeds}>Manage feeds</a>}
      </section>
      <section className="settings-v4-panel">
        <h2>Guests &amp; earnings</h2>
        <div className="profile-line">Gmail pipeline key<strong>{integrations.gmail?'Present':'Missing'}</strong></div>
        <a href={links.guests}>Guest imports</a>
        {links.payouts && <><a href={links.notices}>Payout notices</a><a href={links.payouts}>Settled Airbnb payouts</a></>}
      </section>
      <section className="settings-v4-panel booking-summary">
        <h2>Provider configuration</h2>
        {snapshot.sections.find(s=>s.id==='providers')?.fields.map(f=>
          <div className="profile-line" key={f.key}>{f.label}<strong>{f.value}</strong></div>)}
        <a href={links.oauth}>OAuth diagnostics</a>
      </section>
    </div>
    <aside className="settings-v4-side"><section className="settings-v4-side-card">
      <h2>Local configuration</h2>
      <p>Configuration does not confirm delivery or a successful sync.</p>
      <time dateTime={snapshot.generatedAt}>{new Date(snapshot.generatedAt).toLocaleString()}</time>
      <button className="settings-v4-ghost-button" disabled={busy} onClick={refresh}>
        <RefreshCw size={14}/>Refresh status</button>
      {error && <span role="alert">Refresh failed. Showing the previous snapshot.</span>}
      {checked && <span role="status">Configuration refreshed.</span>}
    </section></aside>
  </div>;
}
