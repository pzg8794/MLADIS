import { useEffect, useState } from 'react';
import type { OpsSettingsSection, ProfileMetadata, ProfileUpdate } from '../../domain/models';

export function GuestDocuments({section, profile, onSave}: {
  section: OpsSettingsSection; profile: ProfileMetadata; onSave: (data: ProfileUpdate) => Promise<void>
}) {
  const values = Object.fromEntries(section.fields.map(field => [field.key, String(field.value)]));
  const [draft, edit] = useState<Record<string,string>>(values);
  const [preview, show] = useState(false);
  const [busy, saving] = useState(false);
  const [error, fail] = useState('');
  const [message, notify] = useState('');
  const dirty = Object.keys(values).some(k => draft[k] !== values[k]);
  useEffect(() => {
    if (!dirty) return;
    const warn = (e: BeforeUnloadEvent) => { e.preventDefault(); e.returnValue = true; };
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [dirty]);
  return <form className="guest-documents settings-v4-panel" data-dirty={dirty} aria-busy={busy}
    onSubmit={async e => {
      e.preventDefault();
      if (!dirty || busy || !profile.editable) return;
      saving(true); fail('');
      try {
        await onSave({...draft, section:'documents', revision:profile.revision});
        notify('Documents published.'); show(false);
      } catch (err) { fail(err instanceof Error ? err.message : 'Unable to publish.'); show(false); }
      finally { saving(false); }
    }}>
    <header className="settings-v4-panel__header"><h2>{section.label}</h2>
      <span className="settings-v4-badge">{!profile.editable ? 'Read only' : dirty ? 'Unsaved' : 'Published'}</span></header>
    {['property_rules','damage_terms'].map(prefix => <section key={prefix} style={{minWidth:0,overflowWrap:'anywhere'}}>
      {preview || !profile.editable ? <>
        <h3>{draft[prefix+'_title']}</h3><strong>Version {draft[prefix+'_version']}</strong>
        <p style={{whiteSpace:'pre-wrap'}}>{draft[prefix+'_body']}</p>
      </> : section.fields.filter(f => f.key.startsWith(prefix)).map(f => {
        const props = {name:f.key, value:draft[f.key], required:true, disabled:busy,
          onChange:(e:React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
            edit({...draft,[f.key]:e.target.value}); fail(''); notify('');
          }};
        return <label key={f.key} className="settings-v4-field settings-v4-field--wide">
          <span>{f.label}</span>
          {f.type === 'textarea' ? <textarea {...props} rows={8} style={{width:'100%',resize:'vertical',font:'inherit',padding:12,boxSizing:'border-box',border:'1px solid #ccd6e4',borderRadius:6}}/>
          : <div className="settings-v4-control"><input {...props} maxLength={f.key.endsWith('version') ? 32 : 160}/></div>}
        </label>;
      })}
    </section>)}
    {error && <p role="alert">{error}</p>}<span role="status">{message}</span>
    {profile.editable && <div className="profile-actions" style={{flexWrap:'wrap'}}>
      <button type="button" className="settings-v4-ghost-button" disabled={busy} onClick={() => show(!preview)}>{preview?'Edit':'Preview'}</button>
      <button type="button" className="settings-v4-ghost-button" disabled={!dirty || busy} onClick={() => {edit(values);show(false);fail('');}}>Discard</button>
      <button className="settings-v4-save-button" disabled={!dirty || busy}>Publish documents</button>
    </div>}
    {profile.history && <a href={profile.history}>Change history</a>}
  </form>;
}
