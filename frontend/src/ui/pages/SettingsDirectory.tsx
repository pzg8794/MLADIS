import { useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, ExternalLink, Plus, RefreshCw, Search } from 'lucide-react';
import type { SettingsService } from '../../application/SettingsService';
import type { ProfileMetadata, SettingsRecords } from '../../domain/models';

type Props = {
  collections: string[];
  profile: ProfileMetadata;
  service: SettingsService;
  title: string;
};

export function SettingsDirectory({collections, profile, service, title}: Props) {
  const available = collections.filter(key=>profile.directories[key]);
  const [selected, select] = useState(available[0]);
  const config = profile.directories[selected];
  const [input, type] = useState('');
  const [query, setQuery] = useState({search:'', status:'', page:1});
  const [result, display] = useState<SettingsRecords>();
  const [error, fail] = useState(false);
  function filter(changes: Partial<typeof query>) {
    display(undefined); fail(false);
    setQuery({...query, page:1, ...changes});
  }
  useEffect(()=>{
    if (!config?.list) return;
    let active = true;
    service.records(selected, query.search, query.status, query.page).then(
      data=>{if (active) display(data);}, ()=>{if (active) fail(true);});
    return ()=>{active=false;};
  }, [selected, config?.list, query, service]);
  if (!config) return <section className="settings-v4-panel"><h2>{title}</h2>
    <p>Your account has no access to these records.</p></section>;
  return <div className="settings-v4-layout booking-defaults settings-directory">
    <section className="settings-v4-panel">
      <header className="settings-v4-panel__header">
        <h2>{title}</h2>
        {result && <span className="settings-v4-badge settings-v4-badge--blue">{result.count} {result.count===1?'record':'records'}</span>}
      </header>
      <div className="directory-choices">
        {available.map(key=><button key={key} type="button" aria-pressed={key===selected}
          className={key===selected?'settings-v4-save-button':'settings-v4-ghost-button'}
          onClick={()=>{select(key);type('');filter({search:'',status:''});}}>{profile.directories[key].label}</button>)}
      </div>
      {config.list ? <>
        <form className="directory-controls" onSubmit={event=>{event.preventDefault();filter({search:input.trim()});}}>
          <input type="search" aria-label="Search records" placeholder={'Search '+config.label.toLowerCase()}
            maxLength={120} value={input} onChange={e=>{type(e.target.value); if(!e.target.value) filter({search:''});}}/>
          <button className="settings-v4-ghost-button" aria-label="Search" title="Search"><Search size={16}/></button>
          {selected !== 'groups' && <select aria-label="Record status" value={query.status} onChange={e=>filter({status:e.target.value,search:input.trim()})}>
            <option value="">All statuses</option><option value="active">Active</option><option value="inactive">Inactive</option>
          </select>}
          <button type="button" title="Refresh records" className="settings-v4-ghost-button" aria-label="Refresh records"
            onClick={()=>filter({page:result?.page ?? 1, search:input.trim()})}><RefreshCw size={15}/></button>
        </form>
        {error ? <p role="alert">Could not load records. Refresh to retry.</p> : !result ? <p role="status">Loading records...</p> :
          <>
            {!result.items.length && <p role="status">No matching records.</p>}
            <div className="directory-rows">{result.items.map(item=><div className="directory-record" key={item.id}>
              <div>{item.url ? <a href={item.url} target="_blank" rel="noopener">{item.title} <ExternalLink size={13}/></a> : item.title}
                <small>{item.detail}</small></div>
              <span className={'settings-v4-badge settings-v4-badge--'+(item.status==='Active'?'green':'orange')}>{item.status}</span>
            </div>)}</div>
            {result.pages>1 && <div className="directory-choices">
              <button className="settings-v4-ghost-button" aria-label="Previous records" disabled={result.page<=1}
                onClick={()=>filter({page:result.page-1})}><ChevronLeft size={16}/></button>
              <span>Page {result.page} of {result.pages}</span>
              <button className="settings-v4-ghost-button" aria-label="Next records" disabled={result.page>=result.pages}
                onClick={()=>filter({page:result.page+1})}><ChevronRight size={16}/></button>
            </div>}
          </>}
      </> : <p>New entries only. Viewing existing records requires additional access.</p>}
    </section>
    <aside className="settings-v4-side"><section className="settings-v4-side-card">
      <h2>{config.label}</h2>
      {selected==='access' && <p>Access rules can grant superuser rights. Check the grant level before saving.</p>}
      {selected==='staff' && <p>Only staff are listed here. Newly created accounts need staff access to enter the console.</p>}
      {config.add && <a href={config.add} target="_blank" rel="noopener"><Plus size={15}/>{selected==='staff'?'Add account':'Add record'}</a>}
      {config.list && <a href={config.list} target="_blank" rel="noopener">{selected==='staff'?'Manage all users':'Manage records'} <ExternalLink size={14}/></a>}
    </section></aside>
  </div>;
}
