// Only request the completed Linux projection. No OAuth tokens in the browser.
(() => {
  const button = document.querySelector('button[data-pipeline]');
  if (!button) return;
  const status = document.getElementById(button.getAttribute('aria-describedby'));
  const guests = button.dataset.pipeline === 'guests';
  const endpoint = new URL(guests ? '?editor=airbnb' : '?source=notices', location.href);
  const csrfmiddlewaretoken = document.querySelector('[name=csrfmiddlewaretoken]').value;
  const request = async action => {
    const response = await fetch(endpoint, {
      method: 'POST', mode: 'same-origin', redirect: 'error',
      body: new URLSearchParams({csrfmiddlewaretoken, action})
    });
    if (!response.ok) throw new Error();
    return response.json();
  };

  function preview() {
    const form = document.createElement('form');
    form.method = 'post';
    form.action = endpoint;
    for (const [name, value] of Object.entries({csrfmiddlewaretoken, action: 'pipeline-preview'})) {
      const field = document.createElement('input');
      Object.assign(field, {type: 'hidden', name, value});
      form.append(field);
    }
    document.body.append(form);
    form.submit();
  }

  async function load(manual) {
    button.disabled = true;
    status.textContent = 'Checking Airbnb notices…';
    try {
      let data = await request('pipeline');
      const after = data.after || 0;
      for (let i = 0; data.pending || data.at <= after; i++) {
        if (i >= 45) throw new Error();
        await new Promise(resolve => setTimeout(resolve, 1000));
        if (!button.isConnected) return;
        data = await request('status');
      }
      if (!button.isConnected) return;
      if (guests && manual) return preview();
      if (!guests && data.through > Number(button.dataset.through)) {
        const response = await fetch(endpoint, {mode: 'same-origin', redirect: 'error', cache: 'no-store'});
        if (!response.ok) throw new Error();
        const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
        const stamp = Number(doc.querySelector('#payout-load')?.dataset.through);
        if (!(stamp >= data.through)) throw new Error();
        if (!button.isConnected) return;
        const list = document.querySelector('.ops-notice-list');
        for (const selector of ['.payout-summary', '.payout-lines']) {
          list.querySelector(selector).replaceWith(doc.querySelector('.ops-notice-list ' + selector));
        }
        button.dataset.through = String(stamp);
      }
      const time = new Date(data.through * 1000).toLocaleString();
      status.textContent = guests
        ? `Gmail · ${time} · ${data.count} matched · ${data.review} to review`
        : `Gmail checked · ${time}`;
      if (data.queued) status.textContent += ' · Drive pending';
    } catch {
      status.textContent = 'Refresh not confirmed. Retry Load from Gmail.';
    } finally {
      button.disabled = false;
    }
  }

  button.addEventListener('click', () => load(true));
  if (button.dataset.auto === 'yes') load(false);
})();
