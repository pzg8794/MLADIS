import { TeamRouting } from './TeamRouting';
import { useEffect, useState } from 'react';
import { Bell, MessageCircle, Monitor, Smartphone } from 'lucide-react';
import { operatorInbox, type AlertSettings, type Preferences } from '../../application/OperatorInbox';

export function PersonalAlerts() {
  const [data, set] = useState<AlertSettings>();
  const [draft, edit] = useState<Preferences>();
  const [device, identify] = useState('');
  const [busy, lock] = useState(false);
  const [error, fail] = useState('');
  const [message, say] = useState('');
  const dirty = JSON.stringify(data?.preferences)!==JSON.stringify(draft);
  const connected = !!data?.channels.devices.includes(device);
  async function run(call: ()=>Promise<AlertSettings>, success='') {
    lock(true); fail(''); say('');
    try {
      const value = await call();
      set(value); edit(value.preferences); say(success);
      identify(await operatorInbox.device().catch(()=>''));
    } catch (e) {fail(e instanceof Error ? e.message : 'Unable to update alerts.');}
    finally {lock(false);}
  }
  useEffect(()=>{void run(()=>operatorInbox.settings());},[]);
  useEffect(()=>{
    if (!dirty) return;
    const unload = (e: BeforeUnloadEvent)=>{e.preventDefault();e.returnValue=true;};
    window.addEventListener('beforeunload', unload);
    return ()=>window.removeEventListener('beforeunload', unload);
  },[dirty]);
  if (!draft || !data) return <section className="settings-v4-panel notification-channels">
    {error ? <button type="button" onClick={()=>run(()=>operatorInbox.settings())}>Retry personal alerts</button> : 'Loading personal alerts…'}
  </section>;
  const {channels,contact,analytics,drafts} = data;
  const names = {sms:'SMS', whatsapp:'WhatsApp'};
  const hasDrafts = draft.manual.sms || draft.manual.whatsapp;
  function update(change: Partial<Preferences>) {edit({...draft!,...change}); say(''); fail('');}
  const topics = {reservations:'Reservations',maintenance:'Maintenance',deposits:'Deposits',system:'Email failures'};
  return <section className="settings-v4-panel notification-channels personal-alerts" data-dirty={dirty} aria-busy={busy}>
    <h2>My staff notifications</h2>
    <fieldset disabled={busy}>
      <div className="notification-options">
        <div><label><Monitor size={16}/> In-app<input type="checkbox" role="switch" checked={draft.inbox}
          onChange={e=>update({inbox:e.target.checked})}/></label><span>Inbox in the command bar</span></div>
        <div><strong><Bell size={16}/> Push</strong>
          {connected || (channels.key && operatorInbox.supported()) ?
            <button type="button" className="settings-v4-ghost-button" disabled={dirty}
              onClick={()=>run(()=>connected ? operatorInbox.disconnect(device) : operatorInbox.connect(channels.key),
                connected?'Device disconnected.':'Device connected.')}>{connected?'Disconnect this device':'Enable this device'}</button>
            : <span>{channels.key?'Unsupported browser':'Signing key required'}</span>}
          <small>{channels.devices.length} registered devices</small>
          {channels.devices.length>0 && <button type="button" disabled={dirty} className="settings-v4-ghost-button"
            onClick={()=>{if(window.confirm('Stop push alerts on all your devices?')) void run(()=>operatorInbox.update('disconnectAll'),'All devices disconnected.');}}>Disconnect all</button>}
        </div>
        {(['sms','whatsapp'] as const).map(key=><div key={key}>
          <label>{key==='sms'?<Smartphone size={16}/>:<MessageCircle size={16}/>}{key==='sms'?'SMS':'WhatsApp'}
            <input type="checkbox" role="switch" checked={draft.manual[key]}
              onChange={e=>update({manual:{...draft.manual,[key]:e.target.checked}})}/>
          </label>
          <span>Manual drafts {draft.manual[key]?'on':'off'}</span>
          <details><summary>{names[key]} preview</summary>
            <small>Sample · Confirmed reservation</small>
            <p>{drafts.preview[key]}</p>
          </details>
          {(channels[key] || draft[key] || (key==='whatsapp' && channels.serviceReplies)) &&
            <label>{channels[key]?'Automatic alerts':key==='whatsapp' && channels.serviceReplies?'STATUS replies':'Automatic alerts unavailable'}
              <input type="checkbox" checked={draft[key]} onChange={e=>update({[key]:e.target.checked})}/>
            </label>}
        </div>)}
      </div>
      <div className="alert-topics">
        {Object.entries(topics).map(([key,label])=><label key={key}>
          <input type="checkbox" checked={draft.topics.includes(key)} onChange={e=>update({topics:e.target.checked?
            [...draft.topics,key]:draft.topics.filter(topic=>topic!==key)})}/>{label}
        </label>)}
      </div>
      <label className="profile-line">Quiet hours<input type="checkbox" role="switch" checked={draft.quiet}
        onChange={e=>update({quiet:e.target.checked})}/></label>
      <p>Quiet hours delay automatic delivery only. Manual drafts are never sent automatically.</p>
      {draft.quiet && <div className="alert-hours">
        {(['start','end'] as const).map(key=><label key={key}>{key==='start'?'Start time':'End time'}
          <input type="time" value={draft[key]} onChange={e=>update({[key]:e.target.value})}/></label>)}
        <label>Time zone<select value={draft.zone} onChange={e=>update({zone:e.target.value})}>
          {channels.zones.map(zone=><option key={zone}>{zone}</option>)}
        </select></label>
      </div>}
      <details>
        <summary>Inbox templates &amp; unread reminders</summary>
        <div className="alert-hours">
          {Object.entries(topics).map(([key,label])=><label key={key}>{label} prefix
            <input maxLength={40} value={draft.titles[key] || ''} placeholder="Default" onChange={e=>update({titles:{...draft.titles,[key]:e.target.value}})}/>
          </label>)}
          <label>Remind me once<select value={draft.reminder} onChange={e=>update({reminder:Number(e.target.value)})}>
            <option value={0}>Off</option>
            {[15,30,60].map(m=><option key={m} value={m}>After {m} minutes unread</option>)}
          </select></label>
        </div>
      </details>
      <div className="alert-actions">
        <button type="button" className="settings-v4-save-button" disabled={!dirty}
          onClick={()=>run(()=>operatorInbox.update('preferences',{preferences:draft}),'Preferences saved.')}>Save my alerts</button>
        <button type="button" className="settings-v4-ghost-button" disabled={!dirty} onClick={()=>update(data.preferences)}>Undo edits</button>
        <button type="button" className="settings-v4-ghost-button" disabled={dirty || (!draft.inbox && !channels.devices.length && !hasDrafts)}
          onClick={()=>run(()=>operatorInbox.update('test'),hasDrafts?'Test created. Review your manual drafts below.':'Test created for inbox or registered push devices.')}>Test my alerts</button>
        <button type="button" className="settings-v4-ghost-button" disabled={dirty}
          onClick={()=>run(()=>operatorInbox.settings())}>Refresh status</button>
      </div>
      {error && <span role="alert">{error}</span>}
      <span role="status">{dirty?'Unsaved personal preferences':message}</span>
    </fieldset>
    <section className="manual-queue" aria-label="Manual send queue">
      <h3>Manual send queue ({drafts.count})</h3>
      {drafts.count > 10 && <small>Oldest 10 shown</small>}
      {!drafts.count && <span>No drafts waiting.</span>}
      {drafts.items.map(item => <article key={item.id}>
        <strong>{names[item.channel]} · {item.topic}</strong>
        <time dateTime={item.created}>{new Date(item.created).toLocaleString()}</time>
        <p>{item.body}</p>
        <div className="alert-actions">
          <button type="button" disabled={busy} className="settings-v4-ghost-button" onClick={async()=>{
            fail(''); say('');
            try { await navigator.clipboard.writeText(item.body); say('Draft copied. Nothing sent.'); }
            catch { fail('Clipboard unavailable. Select the draft text to copy it.'); }
          }}>Copy text</button>
          {contact && <a href={item.channel==='sms'?'sms:'+contact.phone:'https://wa.me/'+contact.phone.slice(1)}
            target={item.channel==='sms'?undefined:'_blank'} rel="noreferrer">Open {names[item.channel]} · Office</a>}
          <button type="button" disabled={busy||dirty} className="settings-v4-ghost-button" onClick={()=>{
            if (window.confirm('Already sent this message yourself? This only records your confirmation.'))
              void run(()=>operatorInbox.update('markManual',{id:item.id}),'Marked as sent manually.');
          }}>Mark sent</button>
          <button type="button" disabled={busy||dirty} className="settings-v4-ghost-button" onClick={()=>{
            if (window.confirm('Dismiss this draft without sending?'))
              void run(()=>operatorInbox.update('dismissDraft',{id:item.id}),'Draft dismissed.');
          }}>Dismiss</button>
        </div>
      </article>)}
    </section>
    {contact && <div className="alert-actions"><strong>Contact the office manually</strong>
      <a href={'sms:'+contact.phone}>SMS</a><a href={'https://wa.me/'+contact.phone.slice(1)} target="_blank" rel="noreferrer">WhatsApp</a>
      <a href={'mailto:'+contact.email}>{contact.email}</a></div>}
    {data.routing && <TeamRouting initial={data.routing}
      onSaved={result=>set(current=>current && {...current, drafts:result.drafts, routing:result.routing})}/>}
    <label className="profile-line">My delivery analytics<select disabled={busy||dirty} value={analytics.days}
      onChange={e=>{const days=Number(e.target.value);void run(()=>operatorInbox.settings(days));}}>
      {[1,7,30].map(n=><option key={n} value={n}>{n===1?'24 hours':n+' days'}</option>)}</select></label>
    <div className="notification-options">{Object.entries({Inbox:analytics.inbox,Read:analytics.read,Unread:analytics.inbox-analytics.read,Escalations:analytics.escalations})
      .map(([key,value])=><div key={key}>{key}<strong>{value}</strong></div>)}</div>
    {analytics.topics.map(row=><div key={row.topic} className="profile-line">{row.topic}<strong>{row.count}</strong></div>)}
    <strong>Push and phone activity</strong>
    {channels.delivery.length===0 && <span>No outgoing alerts</span>}
    {channels.delivery.map(row=><div className="profile-line" key={row.channel+row.status}>
      {row.channel==='wa_reply'?'WhatsApp reply':row.channel==='manual_sms'?'Manual SMS':row.channel==='manual_whatsapp'?'Manual WhatsApp':row.channel} · {row.status==='self_reported'?'marked sent':row.status}<strong>{row.count}</strong></div>)}
    <small>Accepted means the provider accepted the request, not confirmed delivery. Displayed means the browser confirmed showing the notification.</small>
  </section>;
}
