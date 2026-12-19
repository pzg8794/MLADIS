import { NotificationSettings } from './NotificationSettings';
import { GuestDocuments } from './GuestDocuments';
import { AgentSettings } from './AgentSettings';
import { SettingsDirectory } from './SettingsDirectory';
import { SettingsIntegrations } from './SettingsIntegrations';
import { FinanceDeposits } from './FinanceDeposits';
import { useEffect, useMemo, useState } from 'react';
import {
  Bell, CalendarDays, Wallet,
  BriefcaseBusiness, Clock, History, Languages, RotateCcw, Save,
  Bot, BookOpen, Users, Plug,
  CheckCircle2,
  ExternalLink,
  FileText,
  Globe2, Palette,
  Settings2,
  ShieldCheck,
} from 'lucide-react';
import { SettingsFactory } from '../../application/SettingsFactory';
import type { ProfileUpdate, OpsSettingsSection, OpsSettingsSnapshot } from '../../domain/models';
import type { SettingsWorkspace } from '../../domain/settings';
import './admin-page.css';
import './business-profile.css';
import { BookingDefaults } from './BookingDefaults';
import { Branding } from './Branding';

const SECTION_ICONS = {business: BriefcaseBusiness, brand: Palette, booking: CalendarDays, finance: Wallet,
  documents: FileText, notifications: Bell, agent: Bot, knowledge: BookOpen, access: Users,
  integrations: Plug, providers: ShieldCheck};
const METRIC_ICONS = [Globe2, Bell, FileText, ShieldCheck, Bot, Settings2];
const TONES = ['blue', 'green', 'violet', 'orange'] as const;

function displayValue(value: string | number | boolean) {
  if (typeof value === 'boolean') return value ? 'Enabled' : 'Disabled';
  return value === '' ? 'Not configured' : String(value);
}

function SettingsSectionPanel({ section }: { section: OpsSettingsSection }) {
  return (
    <section className="settings-v4-panel settings-v4-panel--span-2">
      <header className="settings-v4-panel__header">
        <div>
          <h2>{section.label}</h2>
          <p>{section.description}</p>
        </div>
        <span className={`settings-v4-badge settings-v4-badge--${section.statusTone}`}>
          {section.status}
        </span>
      </header>
      <div className="settings-v4-form-grid">
        {section.fields.map((field) => (
          <div className={`settings-v4-field${field.type === 'textarea' ? ' settings-v4-field--wide' : ''}`} key={field.key}>
            <span>{field.label}</span>
            <div className="settings-v4-control settings-v4-control--readonly">
              <strong>{displayValue(field.value)}</strong>
              {typeof field.value === 'boolean' && (
                field.value
                  ? <CheckCircle2 aria-label="Enabled" size={16} />
                  : <span aria-label="Disabled">Off</span>
              )}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}

function BusinessProfile({ snapshot, onSave }: {
  snapshot: OpsSettingsSnapshot;
  onSave: (next: ProfileUpdate) => Promise<void>;
}) {
  const { profile } = snapshot;
  const fields = snapshot.sections.find(item => item.id === 'business')!.fields;
  const initial = useMemo(() => Object.fromEntries(fields.map(field => [field.key, String(field.value)])), [fields]);
  const [draft, setDraft] = useState(initial);
  const [saving, setSaving] = useState(false);
  const [message, feedback] = useState('');
  const [error, fail] = useState('');
  const dirty = fields.some(field => initial[field.key] !== draft[field.key]);
  useEffect(() => { if (!dirty || saving) setDraft(initial); }, [initial]);
  useEffect(() => {
    if (!dirty) return;
    function leaving(event: BeforeUnloadEvent) { event.preventDefault(); event.returnValue = true; }
    function guard(event: MouseEvent) {
      const link = (event.target as Element)?.closest<HTMLAnchorElement>('a[href]');
      if (!link || link.target || event.ctrlKey || event.metaKey || event.shiftKey) return;
      if (saving || !window.confirm('Discard your unsaved business profile changes?')) {
        event.preventDefault();
        event.stopPropagation();
      }
    }
    window.addEventListener('beforeunload', leaving);
    document.addEventListener('click', guard, true);
    return () => {
      window.removeEventListener('beforeunload', leaving);
      document.removeEventListener('click', guard, true);
    };
  }, [dirty, saving]);

  return <div className="settings-v4-layout profile-layout">
    <div className="settings-v4-main settings-v4-main--business">
      <form aria-busy={saving} className="settings-v4-panel settings-v4-panel--business" onSubmit={async event => {
        event.preventDefault();
        if (saving || !dirty || !profile.editable) return;
        setSaving(true);
        fail('');
        try {
          await onSave({revision: profile.revision, site_name: draft.site_name,
            contact_email: draft.contact_email, public_address_label: draft.public_address_label});
          feedback('Business profile saved.');
        } catch (reason) {
          fail(reason instanceof Error ? reason.message : 'Unable to save. Try again.');
        } finally { setSaving(false); }
      }}>
        <header className="settings-v4-panel__header">
          <h2>Business Information</h2>
          <span className="settings-v4-badge settings-v4-badge--blue">{!profile.editable ? 'Read only' : dirty ? 'Unsaved' : 'Public site'}</span>
        </header>
        <div className="settings-v4-business-grid">
          <div className="settings-v4-form-grid">
            {fields.map(field => <label className="settings-v4-field settings-v4-field--wide" key={field.key}>
              <span>{field.label}</span>
              <div className="settings-v4-control">
                <input type={field.type} name={field.key} value={draft[field.key]} required={field.type !== 'email'}
                  readOnly={!profile.editable} disabled={saving} onChange={event => {
                    setDraft({...draft, [field.key]: event.target.value}); fail(''); feedback('');
                  }} />
              </div>
            </label>)}
          </div>
          <div className="settings-v4-brand-stack">
            <div><span>Business logo</span></div>
            <div className="profile-logo"><img src={profile.logo} alt="Current business logo" /></div>
          </div>
        </div>
        {profile.editable && <div className="profile-actions">
          {error && <span role="alert">{error}</span>}
          <span role="status">{message}</span>
          <button className="settings-v4-ghost-button" type="button" disabled={!dirty || saving}
            onClick={() => { setDraft(initial); fail(''); feedback(''); }}><RotateCcw size={14}/> Discard</button>
          <button className="settings-v4-save-button" type="submit" disabled={!dirty || saving}>
            <Save size={14}/> {saving ? 'Saving...' : 'Save changes'}
          </button>
        </div>}
      </form>
      <section className="settings-v4-panel">
        <h2>Business Settings</h2>
        <div className="profile-line"><Clock size={15}/> Time zone <strong>{profile.timezone}</strong></div>
        <div className="profile-line"><Languages size={15}/> Default language <strong>{profile.language}</strong></div>
      </section>
      <section className="settings-v4-panel">
        <h2>Public Preview</h2>
        <strong>{draft.site_name}</strong>
        <span>{draft.public_address_label}</span>
        <span>{draft.contact_email}</span>
      </section>
    </div>
    <aside className="settings-v4-side">
      <section className="settings-v4-side-card">
        <h2>Environment</h2>
        {snapshot.sections.find(item => item.id === 'providers')?.fields.map(field =>
          <div className="profile-line" key={field.key}>{field.label}<strong>{displayValue(field.value)}</strong></div>)}
      </section>
      <section className="settings-v4-side-card">
        <h2>Last updated</h2>
        <time dateTime={profile.revision}>{new Date(profile.revision).toLocaleString()}</time>
        {profile.editable && <a className="settings-v4-side-link" href={profile.history} target="_blank" rel="noopener">
          <History size={14}/> Change history <ExternalLink size={12}/></a>}
      </section>
    </aside>
  </div>;
}

export function OpsSettingsPage() {
  const settingsService = useMemo(() => SettingsFactory.create(), []);
  const [workspace, setWorkspace] = useState<SettingsWorkspace | null>(null);
  const [activeSection, setActiveSection] = useState('');
  const [attempt, retry] = useState(0);

  useEffect(() => {
    let active = true;
    settingsService.loadWorkspace().then((next) => {
      if (!active) return;
      setWorkspace(next);
      const requested = new URLSearchParams(location.search).get('section');
      setActiveSection(next.snapshot?.sections.find(section=>section.id === requested)?.id ?? next.snapshot?.sections[0]?.id ?? '');
    });
    return () => { active = false; };
  }, [settingsService, attempt]);

  const snapshot = workspace?.snapshot;
  const selected = snapshot?.sections.find((section) => section.id === activeSection);
  const showSummary = activeSection === 'documents' || activeSection === 'providers';

  return (
    <main tabIndex={0} aria-label="Settings" className="dashboard-content settings-v4-page">
      <section className="settings-v4-titlebar">
        <div>
          <h1>Settings</h1>
          <p>Manage your business, guest documents, notifications and integrations.</p>
        </div>
        {snapshot?.profile.editable && showSummary && (
          <div className="settings-v4-titlebar__actions">
            <a className="settings-v4-side-button" href={snapshot.adminUrls.site_settings}>
              <Settings2 size={15} /> Site settings <ExternalLink size={13} />
            </a>
          </div>
        )}
      </section>

      {snapshot ? (
        <>
          {showSummary && <section className="settings-v4-metric-row" aria-label="Configuration summary">
            {snapshot.summaryCards.map((metric, index) => {
              const Icon = METRIC_ICONS[index % METRIC_ICONS.length];
              return (
                <article className={`settings-v4-metric settings-v4-metric--${TONES[index % TONES.length]}`} key={metric.label}>
                  <span className={`settings-v4-icon-badge settings-v4-icon-badge--${TONES[index % TONES.length]}`}>
                    <Icon size={17} />
                  </span>
                  <div>
                    <span>{metric.label}</span>
                    <strong>{metric.value}</strong>
                    <small>{metric.caption}</small>
                  </div>
                </article>
              );
            })}
          </section>}

          <nav className="settings-v4-tabs" aria-label="Settings sections">
            {snapshot.sections.map(section => {
              const Icon = SECTION_ICONS[section.id as keyof typeof SECTION_ICONS] ?? Settings2;
              return (
                <button
                  className={section.id === activeSection ? 'is-active' : ''}
                  aria-pressed={section.id === activeSection}
                  key={section.id}
                  onClick={() => {
                    if (section.id === activeSection) return;
                    if (document.querySelector('.settings-v4-page [aria-busy="true"]')) return;
                    if (document.querySelector('.brand-editor[data-dirty="true"]') &&
                        !window.confirm('Discard your unsaved branding changes?')) return;
                    if (document.querySelector('.guest-documents[data-dirty="true"], .booking-defaults[data-dirty="true"], .personal-alerts[data-dirty="true"], .team-routing[data-dirty="true"]') &&
                        !window.confirm('Discard unsaved settings?')) return;
                    setActiveSection(section.id);
                    const url = new URL(location.href);
                    url.searchParams.set('section',section.id);
                    window.history.replaceState(window.history.state, '', url);
                  }}
                  type="button"
                >
                  <Icon size={15} /> {section.label}
                </button>
              );
            })}
          </nav>

          {activeSection === 'integrations' && <SettingsIntegrations initial={snapshot} service={settingsService}/>}
          {activeSection === 'access' && <SettingsDirectory key="access" title="Roles & Access"
            collections={['staff','groups','access']} profile={snapshot.profile} service={settingsService}/>}
          {activeSection === 'knowledge' && <SettingsDirectory key="knowledge" title="Knowledge Base"
            collections={['faqs','sources']} profile={snapshot.profile} service={settingsService}/>}
          {activeSection === 'agent' && <AgentSettings snapshot={snapshot}
            onSave={async update => setWorkspace(await settingsService.saveProfile(update))} />}
          {activeSection === 'notifications' && <NotificationSettings snapshot={snapshot}
            onSave={async update => setWorkspace(await settingsService.saveProfile(update))} />}
          {activeSection === 'finance' && <FinanceDeposits snapshot={snapshot} service={settingsService}
            onSave={async update => setWorkspace(await settingsService.saveProfile(update))} />}
          {activeSection === 'booking' && <BookingDefaults snapshot={snapshot}
            onSave={async update => setWorkspace(await settingsService.saveProfile(update))} />}
          {activeSection === 'brand' && <Branding snapshot={snapshot}
            onSave={async data => setWorkspace(await settingsService.saveBranding(data))} />}
          <div hidden={activeSection !== 'business'}>
            <BusinessProfile snapshot={snapshot} onSave={async update => setWorkspace(await settingsService.saveProfile(update))} />
          </div>
          {showSummary && <div className="settings-v4-layout" data-settings-source={workspace.source}>
            <div className="settings-v4-main settings-v4-main--dense">
              {selected?.id === 'documents' ? <GuestDocuments section={selected} profile={snapshot.profile}
                onSave={async update => setWorkspace(await settingsService.saveProfile(update))} />
                : selected && <SettingsSectionPanel section={selected} />}
            </div>
            <aside className="settings-v4-side">
              <section className="settings-v4-side-card">
                <h2>Authoritative controls</h2>
                <p>{activeSection === 'documents' ? 'Revised wording requires a new document version. Publishing updates the guest terms.' : 'Configuration does not confirm provider availability.'}</p>
                {snapshot.adminUrls.site_settings && <a className="settings-v4-side-link" href={snapshot.adminUrls.site_settings}>Site settings <ExternalLink size={13} /></a>}
                <a className="settings-v4-side-link" href={snapshot.adminUrls.oauth}>OAuth diagnostics <ExternalLink size={13} /></a>
                {snapshot.adminUrls.agent_faq && <a className="settings-v4-side-link" href={snapshot.adminUrls.agent_faq}>Agent knowledge <ExternalLink size={13} /></a>}
                <a className="settings-v4-side-link" href={snapshot.adminUrls.users}>Users and access <ExternalLink size={13} /></a>
              </section>
            </aside>
          </div>}
        </>
      ) : !workspace ? <p role="status">Loading settings...</p> : (
        <section className="settings-v4-panel" role="status">
          <h2>Settings are unavailable</h2>
          <button className="settings-v4-ghost-button" onClick={() => { setWorkspace(null); retry(attempt + 1); }}>Try again</button>
        </section>
      )}
    </main>
  );
}
