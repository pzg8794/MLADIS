import { useEffect, useState } from 'react';
import { operatorInbox, type Team, type AlertSettings } from '../../application/OperatorInbox';

export function TeamRouting({initial, onSaved}:{initial:Team; onSaved:(data:AlertSettings)=>void}) {
  const [base, commit] = useState(initial);
  const [draft, edit] = useState(initial.policy);
  const [name, rename] = useState('');
  const [message, say] = useState('');
  const [busy, lock] = useState(false);
  const dirty = JSON.stringify(base.policy)!==JSON.stringify(draft);
  const {groups,routes,templates,levels} = draft;
  const names = Object.keys(groups);
  const options = names.map(n=><option key={n}>{n}</option>);
  function change(patch:Partial<Team['policy']>) {edit({...draft,...patch}); say('');}
  useEffect(()=>{
    if (!dirty) return;
    const unload = (e: BeforeUnloadEvent)=>{e.preventDefault();e.returnValue=true;};
    window.addEventListener('beforeunload', unload);
    return ()=>window.removeEventListener('beforeunload', unload);
  },[dirty]);
  async function save(){
    lock(true);
    try {
      const result = await operatorInbox.update('routing',{version:base.version,policy:draft});
      const {routing} = result;
      if (!routing) throw new Error('Settings permission required.');
      onSaved(result);
      commit(routing);edit(routing.policy);say('Team routing saved.');
    } catch(e){say(e instanceof Error?e.message:'Unable to save routing.');}
    finally {lock(false);}
  }
  return <details className="team-routing" data-dirty={dirty}>
    <summary>Recipient groups, templates &amp; escalation {dirty?'· Unsaved':''}</summary>
    <fieldset disabled={busy} onKeyDown={e=>{if(e.key==='Enter' && e.target instanceof HTMLInputElement)e.preventDefault();}}>
      <h3>Recipient groups</h3>
      <div className="alert-actions"><input aria-label="Group name" placeholder="Group name" maxLength={40}
        value={name} onChange={e=>rename(e.target.value)}/>
        <button className="settings-v4-ghost-button" type="button" disabled={!/^[a-z0-9][a-z0-9 _-]*$/i.test(name.trim()) || names.includes(name.trim()) || names.length>=20}
          onClick={()=>{change({groups:{...groups,[name.trim()]:[]}});rename('');}}>Add group</button></div>
      {Object.entries(groups).map(([n,ids])=><div key={n}>
        <strong>{n}</strong>
        <div className="alert-topics">{base.members.map(m=><label key={m.id}>
          <input type="checkbox" checked={ids.includes(m.id)} onChange={e=>change({groups:{...groups,[n]:e.target.checked?[...ids,m.id]:ids.filter(id=>id!==m.id)}})}/>{m.name}</label>)}</div>
        {!ids.length && <small>Select at least one staff member.</small>}
        {Object.values(routes).includes(n)||levels.some(l=>l.group===n)?<small>In use</small>:
        <button type="button" className="settings-v4-ghost-button" onClick={()=>{const copy={...groups};delete copy[n];change({groups:copy});}}>Remove group</button>}
      </div>)}
      <h3>Initial recipients</h3>
      <div className="route-grid">{Object.entries(routes).map(([topic,group])=><label key={topic}>{topic}
        <select value={group} onChange={e=>change({routes:{...routes,[topic]:e.target.value}})}>
          <option value="">All staff</option>{options}</select></label>)}</div>
      <h3>Escalate unread inbox alerts</h3>
      <small>Minutes from the original alert, in increasing order. Reading stops escalation. Personal subscriptions apply.</small>
      {levels.map((level,i)=><div className="alert-actions" key={i}>
        <label>After (minutes)<input type="number" min="1" max="1440" value={level.minutes||''}
          onChange={e=>change({levels:levels.map((l,j)=>j===i?{...l,minutes:Number(e.target.value)}:l)})}/></label>
        <label>Notify<select value={level.group} onChange={e=>change({levels:levels.map((l,j)=>j===i?{...l,group:e.target.value}:l)})}>{options}</select></label>
        <button type="button" className="settings-v4-ghost-button" onClick={()=>change({levels:levels.filter((_,j)=>j!==i)})}>Remove level</button>
      </div>)}
      <button type="button" className="settings-v4-ghost-button" disabled={!names.length || levels.length>=3}
        onClick={()=>change({levels:[...levels,{group:names[0],minutes:(levels[levels.length-1]?.minutes||0)+15}]})}>Add escalation</button>
      <h3>Staff templates</h3>
      <small>Use {'{topic}'} and {'{event}'}. No private details. Phone channels require separate activation.</small>
      <div className="route-grid">{Object.entries(templates).map(([key,value])=><div key={key}>
        <label>{key}<input aria-label={key+' template'} maxLength={100} value={value}
          onChange={e=>change({templates:{...templates,[key]:e.target.value}})}/></label>
        <small>{value.split('{topic}').join('reservations').split('{event}').join('New inquiry')}</small>
      </div>)}</div>
      <div className="alert-actions">
        <button type="button" className="settings-v4-save-button" disabled={!dirty||Object.values(groups).some(ids=>!ids.length)} onClick={save}>Save team routing</button>
        <button type="button" className="settings-v4-ghost-button" disabled={!dirty} onClick={()=>change(base.policy)}>Discard edits</button>
      </div>
      <span role="status">{message}</span>
    </fieldset>
  </details>;
}
