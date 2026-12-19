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
  const {channels,contact,analytics} = data;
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
            <input type="checkbox" role="switch" disabled={!channels[key] && !draft[key] && !(key==='whatsapp' && channels.serviceReplies)} checked={draft[key]}
              onChange={e=>update({[key]:e.target.checked})}/>
          </label>
          <span>{channels[key]?'Verified staff destination configured':
            key==='sms'?'Off · Google Voice does not support automatic texts':
            channels.serviceReplies?'Replies only · Text STATUS for your unread count':'Off · WhatsApp API and staff number required'}</span>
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
      <p>Delays push and phone alerts only. The inbox and booking emails stay current.</p>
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
        <button type="button" className="settings-v4-ghost-button" disabled={dirty || (!draft.inbox && !channels.devices.length)}
          onClick={()=>run(()=>operatorInbox.update('test'),'Test created for inbox or registered push devices.')}>Test my alerts</button>
        <button type="button" className="settings-v4-ghost-button" disabled={dirty}
          onClick={()=>run(()=>operatorInbox.settings())}>Refresh status</button>
      </div>
      {error && <span role="alert">{error}</span>}
      <span role="status">{dirty?'Unsaved personal preferences':message}</span>
    </fieldset>
    {contact && <div className="alert-actions"><strong>Contact the office manually</strong>
      <a href={'sms:'+contact.phone}>SMS</a><a href={'https://wa.me/'+contact.phone.slice(1)} target="_blank" rel="noreferrer">WhatsApp</a>
      <a href={'mailto:'+contact.email}>{contact.email}</a></div>}
    {data.routing && <TeamRouting initial={data.routing}/>}
    <label className="profile-line">My delivery analytics<select disabled={busy||dirty} value={analytics.days}
      onChange={e=>{const days=Number(e.target.value);void run(()=>operatorInbox.settings(days));}}>
      {[1,7,30].map(n=><option key={n} value={n}>{n===1?'24 hours':n+' days'}</option>)}</select></label>
    <div className="notification-options">{Object.entries({Inbox:analytics.inbox,Read:analytics.read,Unread:analytics.inbox-analytics.read,Escalations:analytics.escalations})
      .map(([key,value])=><div key={key}>{key}<strong>{value}</strong></div>)}</div>
    {analytics.topics.map(row=><div key={row.topic} className="profile-line">{row.topic}<strong>{row.count}</strong></div>)}
    <strong>Push and phone activity</strong>
    {channels.delivery.length===0 && <span>No outgoing alerts</span>}
    {channels.delivery.map(row=><div className="profile-line" key={row.channel+row.status}>
      {row.channel==='wa_reply'?'WhatsApp reply':row.channel} · {row.status}<strong>{row.count}</strong></div>)}
    <small>Accepted means the provider accepted the request, not confirmed delivery. Displayed means the browser confirmed showing the notification.</small>
  </section>;
}
