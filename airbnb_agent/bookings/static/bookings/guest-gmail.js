// Delegated Gmail access lasts for this scan only. Do not attach it to MLADIS login.
(() => {
  const button = document.getElementById('guest-gmail');
  const status = document.getElementById('guest-gmail-status');
  const scope = 'https://www.googleapis.com/auth/gmail.readonly';
  const query = 'from:airbnb.com {subject:"Reservation confirmed" subject:"Reserva confirmada" subject:cancelled subject:canceled subject:cancelada subject:cancellation subject:cancelacion}';
  const codePattern = /\bHM[A-Z0-9]{8}\b/g;
  let busy = false;

  function finish(message) {
    busy = false;
    button.disabled = false;
    status.textContent = message;
  }

  function parts(part) {
    if (part.filename || part.body?.attachmentId) return [];
    if (part.parts) return part.parts.flatMap(parts);
    if (!part.body?.data || !['text/plain', 'text/html'].includes(part.mimeType)) return [];
    const bytes = atob(part.body.data.replace(/-/g, '+').replace(/_/g, '/'));
    const text = new TextDecoder().decode(Uint8Array.from(bytes, ch => ch.charCodeAt(0)));
    // Never mount remote mail markup or load remote images.
    return [part.mimeType === 'text/plain' ? text : text.replace(/<[^>]*>/g, ' ')
      .replace(/&nbsp;|&#160;/gi, ' ').replace(/&#47;|&#x2f;/gi, '/') +
      ' ' + (text.match(/airbnb\.com\/rooms\/\d+/gi) || []).join(' ')];
  }

  function extract(payload, internalDate) {
    const header = name => payload.headers.find(h => h.name.toLowerCase() === name)?.value || '';
    if (!/@(?:[\w-]+\.)*airbnb\.com>?\s*$/i.test(header('from')) ||
        !/^\s*mx\.google\.com;[\s\S]*?\bdmarc=pass\b[^;]*?\bheader\.from=(?:[\w-]+\.)*airbnb\.com\b/i.test(header('authentication-results'))) return null;
    const clean = text => text.replace(/[\u200b\u200e\u200f\u2066-\u2069]/g, '').replace(/\s+/g, ' ').trim();
    const subject = clean(header('subject'));
    const text = clean(parts(payload).join(' '));
    const codes = [...new Set((subject + ' ' + text).match(codePattern))];
    const arrival = /^(?:Reservation confirmed|Reserva confirmada)\s*[-:–]\s*(.+?)\s+(?:arrives|llega)\b/i.exec(subject);
    if (!arrival || codes.length !== 1) return {hold: codes};
    const rooms = [...new Set([...text.matchAll(/airbnb\.com\/rooms\/(\d+)/gi)].map(m => m[1]))];
    // Plain text can flatten both column headers ahead of both dates.
    const labeled = text.replace(/check[- ]?in +check[- ]?out +([a-z]{3}, [a-z]{3} \d{1,2}(?:, \d{4})?) +([a-z]{3}, [a-z]{3} \d{1,2}(?:, \d{4})?)/gi,
      'Check-in $1 Checkout $2');
    const titleDate = value => value.toLowerCase().replace(/\b[a-z]/g, c => c.toUpperCase());
    const dates = key => [...new Set([...labeled.matchAll(new RegExp(
      'check[- ]?' + key + '[: ]+([\\p{L}]+),?\\.? (\\p{L}+ \\d{1,2}, \\d{4}|\\d{1,2} de [\\p{L}]+ de \\d{4})', 'giu'
    ))].map(m => m[2].toLowerCase()))];
    const starts = dates('in'), ends = dates('out');
    if (rooms.length === 1 && !starts.length && !ends.length && Number(internalDate) > 0) {
      // The compact email has no year. Never infer it from the current year.
      const labels = key => [...new Set([...labeled.matchAll(new RegExp(
        'check[- ]?' + key + '[: ]+([a-z]{3}, [a-z]{3} [0-9]{1,2})(?![0-9]|,? [0-9]{4})', 'gi'
      ))].map(m => titleDate(m[1])))];
      const from = labels('in'), to = labels('out');
      if (from.length === 1 && to.length === 1) {
        return {code: codes[0], row: {confirmation_code: codes[0], guest_name: arrival[1],
          listing_id: rooms[0], arrival_label: from[0], departure_label: to[0],
          received: new Date(Number(internalDate)).toISOString().slice(0, 10)}};
      }
    }
    if (rooms.length !== 1 || starts.length !== 1 || ends.length !== 1) return {hold: codes};
    // Feed the existing bilingual parser only the five reservation facts it needs.
    return {code: codes[0], row: {subject: 'Reservation confirmed - ' + arrival[1] + ' arrives',
      body: codes[0] + ' airbnb.com/rooms/' + rooms[0] + ' Check-in on ' + starts[0] + ' Check-out on ' + ends[0]}};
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
    const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(profile.emailAddress.toLowerCase()));
    const mailbox = Array.from(new Uint8Array(hash), v => v.toString(16).padStart(2, '0')).join('');
    const csrfmiddlewaretoken = document.querySelector('[name=csrfmiddlewaretoken]').value;
    let run;
    const fieldsFor = (step, extra) => ({csrfmiddlewaretoken, action: 'gmail',
      scan: JSON.stringify({mailbox, run, step, ...extra})});
    async function checkpoint(step, extra) {
      const response = await fetch('?editor=airbnb', {method: 'POST', redirect: 'error',
        body: new URLSearchParams(fieldsFor(step, extra))});
      const state = await response.json();
      if (!response.ok) throw new Error('checkpoint', {cause: state.error});
      return state;
    }
    let state = await checkpoint('start');
    run = state.run;
    try {
      if (!state.ids) {
        const ids = new Set();
        const q = state.after ? query + ' after:' + state.after : query;
        status.textContent = state.after ? 'Checking recent Airbnb notices…' : 'Indexing Airbnb notices…';
        let pageToken = '';
        do {
          const page = await read('messages', {q, maxResults: 500, pageToken, fields: 'messages/id,nextPageToken,resultSizeEstimate'});
          for (const m of page.messages || []) ids.add(m.id);
          pageToken = page.nextPageToken;
          if (ids.size > 1000) throw new Error('limit');
        } while (pageToken);
        state = await checkpoint('list', {ids: [...ids]});
      }
      while (state.ids.length) {
        const batch = [];
        for (const id of state.ids) {
          status.textContent = 'Checking Airbnb notices: ' + (state.done + batch.length) + ' / ' + state.total;
          const m = await read('messages/' + encodeURIComponent(id), {format: 'full', fields: 'internalDate,payload'});
          batch.push({id, result: extract(m.payload, m.internalDate)});
        }
        state = await checkpoint('batch', {batch});
      }
    } catch (error) {
      await checkpoint('pause').catch(() => {});
      throw error;
    }
    status.textContent = 'Matching Calendar…';
    const form = document.createElement('form');
    form.method = 'post';
    form.action = '?editor=airbnb';
    for (const [name, value] of Object.entries(fieldsFor('finish'))) {
      const input = document.createElement('input');
      input.type = 'hidden';
      input.name = name;
      input.value = value;
      form.append(input);
    }
    document.body.append(form);
    form.submit();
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
          limit: 'Over 1,000 notices. Use the file importer instead.'
        })[error.message] || 'Could not finish reading Gmail. Nothing saved. Retry or use a file.'));
      },
      error_callback: error => finish(error.type === 'popup_failed_to_open' ?
        'Allow Google pop-ups and try again.' : 'Google did not connect. Choose an approved tester account. Nothing saved.')
    });
    status.textContent = 'Choose your Google account.';
    client.requestAccessToken();
  }

  button.addEventListener('click', () => {
    if (busy) return;
    if (!button.dataset.client) return finish('Google is not configured. Use a file instead.');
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
