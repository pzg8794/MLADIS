import { Bell, CheckCheck, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { operatorInbox, type Inbox } from '../../application/OperatorInbox';
import './operator-bell.css';

export function OperatorBell() {
  const [open, setOpen] = useState(false);
  const [data, setData] = useState<Inbox>();
  const [error, fail] = useState(false);
  const panel = useRef<HTMLDivElement>(null);
  const toggle = useRef<HTMLButtonElement>(null);
  const version = useRef(0);
  async function refresh(id?: number | 'all') {
    const request = ++version.current;
    try {
      const response = await (id ? operatorInbox.read(id) : operatorInbox.list());
      if (version.current === request) {setData(response); fail(false);}
      return true;
    } catch { if (version.current === request) fail(true); return false; }
  }
  useEffect(()=>{
    const load = ()=>{ if (!document.hidden) void refresh(); };
    load();
    const interval = setInterval(load, 30000);
    window.addEventListener('mladis:inbox',load);
    document.addEventListener('visibilitychange',load);
    const close = (e: PointerEvent)=>{ if (!panel.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener('pointerdown',close);
    return ()=>{
      clearInterval(interval); window.removeEventListener('mladis:inbox',load);
      document.removeEventListener('visibilitychange',load); document.removeEventListener('pointerdown',close);
    };
  },[]);
  return <div className="operator-bell" ref={panel} onKeyDown={e=>{
    if (e.key==='Escape') {setOpen(false); toggle.current?.focus();}
  }}>
    <button type="button" ref={toggle} className="v4-icon-button" aria-label="Notification inbox"
      title="Notification inbox" aria-expanded={open} onClick={()=>{setOpen(!open); if (!open) void refresh();}}>
      <Bell size={18}/>{!!data?.unread && <span>{data.unread>99?'99+':data.unread}</span>}
    </button>
    {open && <section aria-label="Staff alerts">
      <div><strong>Notifications ({data?.unread ?? '…'})</strong>
        <button type="button" title="Mark all read" aria-label="Mark all read" disabled={!data?.unread}
          onClick={()=>void refresh('all')}><CheckCheck size={18}/></button>
        <button type="button" title="Close" aria-label="Close inbox" onClick={()=>setOpen(false)}><X size={18}/></button>
      </div>
      {error && <button type="button" onClick={()=>void refresh()}>Retry inbox</button>}
      {data && !data.items.length && <p>No notifications yet.</p>}
      {data?.items.map(row=><a key={row.id} href={row.href} data-unread={!row.read}
        onClick={async e=>{e.preventDefault(); if (row.read || await refresh(row.id)) window.location.assign(row.href);}}>
        {row.title}<small>{new Date(row.created).toLocaleString()}</small>
      </a>)}
    </section>}
  </div>;
}
