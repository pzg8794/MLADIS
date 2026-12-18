import { useEffect, useState, type CSSProperties, type ReactNode } from 'react';
import { Check, Copy, ExternalLink, History, RotateCcw, Save, Upload, X } from 'lucide-react';
import type { OpsSettingsSnapshot } from '../../domain/models';
import './branding.css';

const slots = {logo: 'Primary logo', favicon: 'Favicon', dark: 'Dark mode logo'};
type Slot = keyof typeof slots;
type Photo = { file: Blob; url: string };
const colors = ['primary', 'secondary', 'accent', 'neutral'];
const valid = (color: string) => /^#[a-f0-9]{6}$/i.test(color);

async function prepare(file: File, key: Slot): Promise<Photo> {
  if (file.size > 8 * 1024 * 1024 || !/^image\/(jpeg|png|x-icon|vnd.microsoft.icon)$/.test(file.type))
    throw Error('Choose a PNG, JPEG or ICO up to 8 MB.');
  const image = new Image();
  const src = URL.createObjectURL(file);
  try {
    image.src = src;
    await image.decode();
    const scale = Math.min(1, (key === 'favicon' ? 128 : 1024) / Math.max(image.naturalWidth, image.naturalHeight));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
    canvas.getContext('2d')!.drawImage(image, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, 'image/png'));
    if (!blob || blob.size > 2097152) throw Error('Choose a smaller image.');
    return {file: blob, url: URL.createObjectURL(blob)};
  } finally { URL.revokeObjectURL(src); }
}

function Panel({title, subtitle, wide, children}: {
  title: string; subtitle: string; wide?: boolean; children: ReactNode;
}) {
  return <section className={'settings-v4-panel' + (wide ? ' brand-wide' : '')}>
    <header className="settings-v4-panel__header"><div><h2>{title}</h2><p>{subtitle}</p></div></header>
    {children}
  </section>;
}

export function Branding({snapshot, onSave}: {
  snapshot: OpsSettingsSnapshot;
  onSave: (update: FormData) => Promise<void>;
}) {
  const {profile} = snapshot;
  const brand = profile.branding;
  const [theme, setTheme] = useState(brand.theme);
  const [photos, setPhotos] = useState<Partial<Record<Slot, Photo | null>>>({});
  const [busy, setBusy] = useState(false);
  const [notice, report] = useState('');
  const [failure, fail] = useState('');
  const [copied, copy] = useState('');
  const dirty = !!Object.keys(photos).length || Object.keys(theme).some(key => theme[key] !== brand.theme[key]);
  const disabled = busy || !profile.editable;
  const saved = {logo: profile.logo, dark: brand.dark, favicon: brand.favicon};
  const fallback = {logo: brand.fallbackLogo, dark: '', favicon: brand.fallbackIcon};
  const src = (key: Slot) => photos[key] === null ? fallback[key] : photos[key]?.url || saved[key] || fallback[key];
  const name = snapshot.sections.find(s => s.id === 'business')?.fields.find(f => f.key === 'site_name')?.value;
  const site = String(name || '');
  const primary = valid(theme.primary) ? theme.primary : brand.theme.primary;
  const secondary = valid(theme.secondary) ? theme.secondary : brand.theme.secondary;
  const sample = { '--ink': secondary, '--action': primary,
    '--surface': valid(theme.neutral) ? theme.neutral : brand.theme.neutral,
    '--accent': valid(theme.accent) ? theme.accent : brand.theme.accent,
    '--heading': theme.heading + ', system-ui', '--body': theme.body + ', system-ui'
  } as CSSProperties;

  useEffect(() => {
    if (!dirty) return;
    function leave(event: BeforeUnloadEvent) { event.preventDefault(); event.returnValue = true; }
    function guard(event: MouseEvent) {
      const link = (event.target as Element)?.closest<HTMLAnchorElement>('a[href]');
      if (link && !link.target && !event.ctrlKey && !event.metaKey &&
          (busy || !window.confirm('Discard unsaved branding changes?'))) {
        event.preventDefault(); event.stopPropagation();
      }
    }
    window.addEventListener('beforeunload', leave);
    document.addEventListener('click', guard, true);
    return () => {
      window.removeEventListener('beforeunload', leave);
      document.removeEventListener('click', guard, true);
    };
  }, [dirty, busy]);
  const logo = photos.logo?.url, icon = photos.favicon?.url, dark = photos.dark?.url;
  useEffect(() => () => { if (logo) URL.revokeObjectURL(logo); }, [logo]);
  useEffect(() => () => { if (icon) URL.revokeObjectURL(icon); }, [icon]);
  useEffect(() => () => { if (dark) URL.revokeObjectURL(dark); }, [dark]);
  function clear() { fail(''); report(''); copy(''); }
  function change(key: string, value: string) { clear(); setTheme({...theme, [key]:value}); }

  return <form className="brand-editor settings-v4-layout" style={sample} data-dirty={dirty} aria-busy={busy}
    onSubmit={async event => {
      event.preventDefault();
      if (!dirty || disabled) return;
      const data = new FormData();
      data.set('revision', profile.revision);
      data.set('block_revision', brand.blockRevision);
      Object.entries(theme).forEach(([key, value]) => data.set(key, value));
      Object.entries(photos).forEach(([key, photo]) => {
        if (photo) data.set(key, photo.file, key + '.png');
        else data.set('remove_' + key, 'true');
      });
      clear(); setBusy(true);
      try {
        await onSave(data);
        setPhotos({}); report('Branding saved.');
      } catch (reason) {
        const message = reason instanceof Error ? reason.message : 'Unable to save branding.';
        try { fail(JSON.parse(message).error || 'Check your changes.'); } catch { fail(message); }
      } finally { setBusy(false); }
    }}>
    <div className="settings-v4-main settings-v4-main--branding">
      <Panel title="Brand Identity" subtitle="Manage your logos and brand assets." wide>
        <div className="settings-v4-asset-grid">
          {(Object.keys(slots) as Slot[]).map(key => <div key={key}>
            <span>{slots[key]}</span>
            <div className="brand-asset">
              <div className={'art art-' + key}>
                {src(key) ? <img src={src(key)} alt={slots[key]} /> : <small>Not set</small>}
                {!disabled && (photos[key] || (photos[key] !== null && (key === 'logo' ? brand.uploaded : !!saved[key]))) &&
                  <button type="button" title={'Remove ' + slots[key]} aria-label={'Remove ' + slots[key]} onClick={() => {
                    clear(); const next = {...photos};
                    if (next[key]) delete next[key]; else next[key] = null;
                    setPhotos(next);
                  }}><X size={14}/></button>}
              </div>
              <small>{key === 'favicon' ? '32 x 32 • ICO or PNG' : '512 x 512 • PNG or JPG'}</small>
              {profile.editable && <label className="settings-v4-ghost-button"><Upload size={13}/> Upload
                <input disabled={busy} type="file" aria-label={'Upload ' + slots[key]} accept="image/png,image/jpeg,.ico" onChange={async event => {
                  const file = event.target.files?.[0];
                  event.target.value = '';
                  if (!file) return;
                  clear(); setBusy(true);
                  try { const photo = await prepare(file, key); setPhotos(current => ({...current,[key]:photo})); }
                  catch (error) { fail(error instanceof Error ? error.message : 'Invalid image.'); }
                  finally { setBusy(false); }
                }}/>
              </label>}
            </div>
          </div>)}
        </div>
      </Panel>
      <Panel title="Color Palette" subtitle="Define your brand colors.">
        {colors.map(key => <div key={key} className="brand-color">
          <label htmlFor={'hex-' + key}>{key} color</label>
          <div><input type="color" aria-label={'Pick ' + key} disabled={disabled}
            value={valid(theme[key]) ? theme[key] : brand.theme[key]} onChange={e=>change(key,e.target.value.toUpperCase())}/>
          <input id={'hex-' + key} value={theme[key]} pattern="#[0-9a-fA-F]{6}" required maxLength={7}
            readOnly={disabled} onChange={e=>change(key,e.target.value)} />
          <button type="button" title={'Copy ' + key} aria-label={'Copy ' + key} onClick={async () => {
            try { await navigator.clipboard.writeText(theme[key]); copy(key); }
            catch { fail('Clipboard unavailable. Select the color code to copy it.'); }
          }}>{copied === key ? <Check size={14}/> : <Copy size={14}/>}</button></div>
        </div>)}
      </Panel>
      <Panel title="Typography" subtitle="Set your brand fonts.">
        {['heading','body'].map(key => <label key={key} className="settings-v4-field">
          <span>{key === 'heading' ? 'Heading' : 'Body'} font</span>
          <div className="settings-v4-control"><select disabled={disabled} aria-label={key + ' font'} value={theme[key]} onChange={e=>change(key,e.target.value)}>
            {brand.fonts.map(font => <option key={font}>{font}</option>)}
          </select></div>
          <strong style={{fontFamily:theme[key]+', system-ui',fontWeight:key==='heading'?700:400}}>The quick brown fox</strong>
        </label>)}
      </Panel>
      <Panel title="Button Style" subtitle="Preview your calls to action.">
        <div className="brand-buttons"><span>Primary button</span><span>Secondary button</span>
          <a href="/#stays" target="_blank" rel="noopener">Explore stays <ExternalLink size={12}/></a></div>
      </Panel>
      <Panel title="Email Template Preview" subtitle="Sample only. No message is sent.">
        <div className="brand-mail"><header><img src={src('dark') || src('logo')} alt=""/>{site}</header>
          <strong>Hello, guest</strong><span>Thank you for choosing {site} for your stay.</span>
          <span className="brand-cta">View reservation</span>
        </div>
      </Panel>
      <Panel title="Social Preview" subtitle="Sample link appearance.">
        <div className="settings-v4-social-preview"><img src={src('logo')} alt=""/>
          <div><h3>{site}</h3><p>{String(snapshot.sections[0].fields.find(f=>f.key==='public_address_label')?.value || '')}</p>
          <a href="/" target="_blank" rel="noopener">{location.host}</a></div></div>
      </Panel>
      <Panel title="Live Brand Preview" subtitle="Preview your changes before saving." wide>
        <div className="brand-live"><header><img src={src('dark') || src('logo')} alt=""/>{site}
          <a className="brand-cta" href="/#booking" target="_blank" rel="noopener">Book now</a></header>
          <strong>Vacation stays in Santo Domingo Norte</strong></div>
      </Panel>
    </div>
    <aside className="settings-v4-side">
      <section className="settings-v4-side-card"><h2>Branding</h2>
        <span role="status">{notice || (busy ? 'Processing...' : !profile.editable ? 'Read only' : dirty ? 'Unsaved changes' : 'Saved settings')}</span>
        {failure && <span role="alert">{failure}</span>}
        {profile.editable && <div className="brand-actions">
          <button className="settings-v4-save-button" type="submit" disabled={busy || !dirty}><Save size={14}/>Save changes</button>
          <button type="button" className="settings-v4-ghost-button" disabled={busy || !dirty} onClick={()=>{
            setTheme(brand.theme); setPhotos({}); clear();
          }}><RotateCcw size={14}/>Discard</button>
        </div>}
      </section>
      <section className="settings-v4-side-card"><h2>Environment</h2>
        {snapshot.sections.find(s=>s.id==='providers')?.fields.map(f=><div className="profile-line" key={f.key}>{f.label}<strong>{f.value?'Configured':'Not set'}</strong></div>)}
      </section>
      <section className="settings-v4-side-card"><h2>Last updated</h2>
        <time>{new Date(profile.revision).toLocaleString()}</time>
        {profile.editable && <a className="settings-v4-side-link" target="_blank" rel="noopener" href={profile.history}><History size={14}/>Change history</a>}
      </section>
    </aside>
  </form>;
}
