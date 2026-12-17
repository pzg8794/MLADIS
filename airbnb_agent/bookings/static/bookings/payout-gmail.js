// The Google token and full message never leave the owner browser for MLADIS.
(() => {
  const button = document.getElementById('payout-load');
  if (!button || button.disabled) return;
  const status = document.getElementById('payout-state');
  const scope = 'https://www.googleapis.com/auth/gmail.readonly';
  const query = 'from:airbnb.com {subject:"te enviamos un cobro" subject:"payout was sent" subject:"we sent you a payout" subject:"payout has been sent" subject:"payout sent"}';
  let busy = false;

  function finish(message) {
    busy = button.disabled = false;
    status.textContent = message;
  }

  async function digest(value) {
    const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(value));
    return Array.from(new Uint8Array(hash), v => v.toString(16).padStart(2, '0')).join('');
  }

  function plain(part) {
    if (part.filename || part.body?.attachmentId) return '';
    if (part.parts) return part.parts.map(plain).find(Boolean) || '';
    if (!part.body?.data || part.mimeType !== 'text/plain') return '';
    const bytes = atob(part.body.data.replace(/-/g, '+').replace(/_/g, '/'));
    return new TextDecoder().decode(Uint8Array.from(bytes, ch => ch.charCodeAt(0)));
  }

  // Only pass typed facts for the shared parser. Omit names, bank and routing data.
  function extract(payload, address) {
    const header = name => payload.headers.find(h => h.name.toLowerCase() === name)?.value || '';
    if (!/@(?:[\w-]+\.)*airbnb\.com>?\s*$/i.test(header('from')) ||
        header('delivered-to').toLowerCase() !== address ||
        !/^\s*mx\.google\.com;[\s\S]*?\bdmarc=pass\b[^;]*?\bheader\.from=(?:[\w-]+\.)*airbnb\.com(?=[\s;]|$)/i.test(header('authentication-results')) ||
        !/^(te enviamos un cobro|we sent you a payout|(?:your )?payout (?:(?:was|has been) )?sent)\b/i.test(header('subject')))
      return '';
    const lines = plain(payload).replace(/[\u200b\u200e\u200f\u2066-\u2069]/g, '')
      .split(/\r?\n/).map(x => x.replace(/\s+/g, ' ').trim()).filter(Boolean);
    const out = [];
    for (const [i, line] of lines.entries()) {
      if (/^(ID de cobro|Payout ID)$/.test(line)) {
        if (!/^[A-Za-z]-[a-zA-Z0-9]{8,48}$/.test(lines[i+1])) return '';
        out.push(line, lines[i+1]);
      } else if (/^(Hoy tramitamos el pago de USD ?\$[\d,.]+|Total (pagado|paid|payout): \$[\d,.]+ USD)$/i.test(line) ||
                 /^Tu dinero se envió el \d+ de \w+ y debería llegarte a más tardar el *\d+ de \w+ de \d{4}\.$/.test(line) ||
                 /^Your money was sent on \w+ \d+ and should arrive by \w+ \d+, \d{4}\.$/.test(line)) {
        out.push(line);
      } else if (/^(Alojamiento|Reservation|Accommodation) • [\d/]+ - [\d/]+$/.test(line)) {
        const unit = lines[i+1]?.match(/\(\d{1,22}\)$/);
        const code = lines[i+2];
        if (!unit || !/^HM[A-Z0-9]{8}$/.test(code)) return '';
        out.push(line, unit[0], code);
      } else if (/\$[\d,.]+ USD$/.test(line)) {
        const amount = line.match(/(?:^|[^():\-] )(\$[\d,.]+ USD)$/);
        if (!amount) return '';
        out.push(amount[1]);
      }
    }
    return out.join('\n');
  }

  async function scan(token) {
    // A full message costs 60 units. Keep below 6,000 units/user/minute
    // including list calls, without bursts when a background tab resumes.
    const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
    let nextRead = 0;
    async function read(path, params) {
      const url = new URL('https://gmail.googleapis.com/gmail/v1/users/me/' + path);
      url.search = new URLSearchParams(params);
      for (let attempt = 0; ; attempt++) {
        if (performance.now() < nextRead) await wait(nextRead - performance.now());
        nextRead = performance.now() + 700;
        const res = await fetch(url, {headers: {Authorization: 'Bearer ' + token},
          cache: 'no-store', credentials: 'omit', redirect: 'error', referrerPolicy: 'no-referrer',
          signal: AbortSignal.timeout(20000)});
        // With a partial field mask Gmail may return no body for an empty search.
        if (res.status === 204 && path === 'messages') return {messages: []};
        if (res.ok) return res.json();
        const {error} = await res.json().catch(() => ({}));
        const reason = error?.errors?.[0]?.reason;
        if (reason === 'accessNotConfigured' || error?.details?.some(d => d.reason === 'SERVICE_DISABLED'))
          throw new Error('disabled');
        const limited = res.status === 429 || (res.status === 403 &&
          ['userRateLimitExceeded', 'rateLimitExceeded'].includes(reason));
        if (!limited && ![500, 502, 503, 504].includes(res.status)) throw new Error(String(res.status));
        const delay = Math.max(Number(res.headers.get('Retry-After')) || 0, 2 ** attempt);
        if (attempt >= 2 || delay > 60) throw new Error(limited ? 'quota' : 'service');
        const progress = status.textContent;
        status.textContent = 'Gmail is busy. Retrying in ' + delay + 's…';
        await wait(delay * 1000 + Math.random() * 500);
        status.textContent = progress;
      }
    }
    const profile = await read('profile', {fields: 'emailAddress'});
    const address = profile.emailAddress.toLowerCase();
    const mailbox = await digest(address);
    const csrfmiddlewaretoken = document.querySelector('[name=csrfmiddlewaretoken]').value;
    async function checkpoint(batch) {
      const response = await fetch('?source=notices', {method: 'POST', redirect: 'error',
        body: new URLSearchParams({csrfmiddlewaretoken, scan: JSON.stringify({mailbox, batch})})});
      if (!response.ok) throw new Error('checkpoint', {cause: 'Could not save this scan. Refresh and retry.'});
      return response.json();
    }
    const {through, after, seen} = await checkpoint();
    const page = await read('messages', {q: query + ' after:' + after, maxResults: 100,
      fields: 'messages/id,nextPageToken,resultSizeEstimate'});
    if (page.nextPageToken || (!page.messages && page.resultSizeEstimate !== 0)) throw new Error('limit');
    const ids = (page.messages || []).map(m => m.id);
    const messages = {};
    for (const id of ids.filter(k => !seen.includes(k))) {
      status.textContent = 'Checking Airbnb payout notices…';
      const m = await read('messages/' + encodeURIComponent(id), {format: 'full', fields: 'id,internalDate,payload'});
      if (m.id !== id) throw new Error('service');
      const ref = m.payload.headers.find(h => h.name.toLowerCase() === 'message-id')?.value;
      messages[id] = {reference: await digest(ref || mailbox + id), received: Math.floor(Number(m.internalDate)/1000),
        facts: extract(m.payload, address)};
    }
    await checkpoint({through, ids, messages});
    location.reload();
  }

  function choose() {
    const client = window.google.accounts.oauth2.initTokenClient({
      client_id: button.dataset.client, scope, prompt: 'select_account', include_granted_scopes: false,
      callback: result => {
        if (!result.access_token || !result.scope?.split(' ').includes(scope))
          return finish('Read-only Gmail access was not granted. Nothing saved.');
        scan(result.access_token).catch(error => finish(({
          checkpoint: error.cause,
          '403': 'Google refused this Gmail request. Check the selected account and read-only permission. Nothing saved.',
          disabled: 'The Gmail API is disabled for this app. Nothing saved.',
          quota: 'Gmail is rate limiting this scan. Try again later. Nothing saved.',
          service: 'Gmail is temporarily unavailable. Nothing saved.',
          '401': 'Google access expired. Sign in again.',
          limit: 'Incomplete or over 100 results. Check the worker before retrying.'
        })[error.message] || 'Could not finish reading Gmail. Nothing saved. Retry.'));
      },
      error_callback: error => finish(error.type === 'popup_failed_to_open' ?
        'Allow Google pop-ups and try again.' : 'Google did not connect. Choose an approved tester account. Nothing saved.')
    });
    status.textContent = 'Choose your Google account.';
    client.requestAccessToken();
  }

  button.addEventListener('click', () => {
    if (busy) return;
    if (!button.dataset.client) return finish('Google is not configured. Contact the owner.');
    busy = button.disabled = true;
    status.textContent = 'Connecting to Google…';
    const start = () => {
      try { choose(); } catch { finish('Google sign-in unavailable. Try again.'); }
    };
    if (window.google?.accounts?.oauth2) return start();
    const script = document.createElement('script');
    script.src = 'https://accounts.google.com/gsi/client';
    script.onload = start;
    script.onerror = () => finish('Could not load Google sign-in. Try again.');
    document.head.append(script);
  });
})();
