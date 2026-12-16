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
    async function read(path, params) {
      const url = new URL('https://gmail.googleapis.com/gmail/v1/users/me/messages' + path);
      url.search = new URLSearchParams(params);
      const res = await fetch(url, {headers: {Authorization: 'Bearer ' + token},
        cache: 'no-store', credentials: 'omit', redirect: 'error', referrerPolicy: 'no-referrer',
        signal: AbortSignal.timeout(20000)});
      if (!res.ok) throw new Error(String(res.status));
      return res.json();
    }
    const ids = new Set();
    let pageToken = '';
    do {
      const page = await read('', {q: query, maxResults: 500, pageToken, fields: 'messages/id,nextPageToken'});
      for (const m of page.messages || []) ids.add(m.id);
      pageToken = page.nextPageToken;
      if (ids.size > 1000) throw new Error('limit');
    } while (pageToken);
    const found = [], held = new Set(), queue = [...ids];
    for (let i = 0; i < queue.length; i += 4) {
      status.textContent = 'Checking Airbnb notices: ' + i + ' / ' + queue.length;
      const batch = await Promise.all(queue.slice(i, i + 4).map(id =>
        read('/' + encodeURIComponent(id), {format: 'full', fields: 'internalDate,payload'})));
      for (const m of batch) {
        const result = extract(m.payload, m.internalDate);
        if (result?.row) found.push(result);
        for (const code of result?.hold || []) held.add(code);
      }
    }
    const rows = found.filter(r => !held.has(r.code)).map(r => r.row);
    if (!rows.length) return finish('No eligible Airbnb confirmations in this mailbox. Nothing saved.');
    const form = document.createElement('form');
    form.method = 'post';
    form.action = '?editor=airbnb';
    const fields = {csrfmiddlewaretoken: document.querySelector('[name=csrfmiddlewaretoken]').value,
      records: JSON.stringify(rows), action: 'preview', gmail_scanned: ids.size};
    for (const [name, value] of Object.entries(fields)) {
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
          '403': 'Gmail access denied. Check Gmail API access for this Google client.',
          '401': 'Google access expired. Sign in again.',
          '429': 'Gmail is busy. Retry later.',
          limit: 'Over 1,000 notices. Use the file importer instead.'
        })[error.message] || 'Could not finish reading Gmail. Nothing saved. Retry or use a file.'));
      },
      error_callback: error => finish(error.type === 'popup_failed_to_open' ?
        'Allow Google pop-ups and try again.' : 'Google did not connect. Check account access or retry. Nothing saved.')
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
