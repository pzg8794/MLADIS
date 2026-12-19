import { useEffect, useState } from 'react';
import { Bot, ExternalLink, RotateCcw, Save } from 'lucide-react';
import type { OpsSettingsSnapshot, ProfileUpdate } from '../../domain/models';

export function AgentSettings({snapshot, onSave}: {
  snapshot: OpsSettingsSnapshot;
  onSave: (data: ProfileUpdate) => Promise<void>;
}) {
  const {agent, editable, revision, history} = snapshot.profile;
  const [limit, setLimit] = useState(String(agent.limit));
  const [busy, setBusy] = useState(false);
  const [error, fail] = useState('');
  const [message, feedback] = useState('');
  const dirty = limit !== String(agent.limit);
  useEffect(() => {
    if (!dirty) return;
    const warn = (e: BeforeUnloadEvent) => { e.preventDefault(); e.returnValue = true; };
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [dirty]);
  const edit = (next: string) => { setLimit(next); fail(''); feedback(''); };

  return <form className="settings-v4-layout booking-defaults" data-dirty={dirty} aria-busy={busy}
    onSubmit={async event => {
      event.preventDefault();
      if (!dirty || !editable || busy) return;
      setBusy(true); fail('');
      try {
        await onSave({section:'agent', revision, agent_question_limit:limit});
        setLimit(String(Number(limit)));
        feedback('Question limit saved.');
      } catch (e) {fail(e instanceof Error ? e.message : 'Could not save question limit.');}
      finally {setBusy(false);}
    }}>
    <div className="settings-v4-main">
      <section className="settings-v4-panel">
        <h2><Bot size={17}/> Booking agent</h2>
        <label className="settings-v4-field"><span>Questions per signed-in guest</span>
          <div className="settings-v4-control">
            <input type="number" min="0" max="32767" required disabled={!editable || busy}
              value={limit} onChange={e=>edit(e.target.value)} />
          </div>
        </label>
        <p>0 means unlimited. Saving does not reset guest usage.</p>
        <div className="profile-line">Current limit<strong>{agent.limit || 'Unlimited'}</strong></div>
        <div className="profile-line">Model<strong>{agent.model}</strong></div>
        <div className="profile-line">OpenAI key<strong>{agent.configured?'Present':'Missing'}</strong></div>
      </section>
      <section className="settings-v4-panel">
        <h2>Guest conversations</h2>
        <div className="profile-line">All conversations<strong>{agent.counts.total}</strong></div>
        <div className="profile-line">Updated in 24 hours<strong>{agent.counts.recent}</strong></div>
        <div className="profile-line">FAQ answers<strong>{agent.counts.faq}</strong></div>
        <div className="profile-line">Model responses<strong>{agent.counts.model}</strong></div>
        <div className="profile-line">Fallbacks and guardrails<strong>{agent.counts.held}</strong></div>
        <a href={snapshot.adminUrls.agent}>Agent intelligence <ExternalLink size={14}/></a>
      </section>
    </div>
    <aside className="settings-v4-side"><section className="settings-v4-side-card">
      <h2>FairAgent</h2>
      <span role="status">{message || (!editable ? 'Read only' : dirty ? 'Unsaved changes' : 'Saved settings')}</span>
      {error && <span role="alert">{error}</span>}
      {editable && <>
        <button className="settings-v4-save-button" disabled={!dirty || busy}><Save size={14}/>Save changes</button>
        <button type="button" className="settings-v4-ghost-button" disabled={!dirty || busy}
          onClick={()=>edit(String(agent.limit))}><RotateCcw size={14}/>Discard</button>
        <a href={history}>Change history</a>
      </>}
    </section></aside>
  </form>;
}
