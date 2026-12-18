// Both console shells share a per-tab history. Never replay POSTs or leave the console.
(() => {
  const dashboard = '/ops/dashboard/';
  const nav = window.navigation;
  const isRead = document.currentScript.dataset.method === 'GET';
  if (isRead && nav?.currentEntry) {
    nav.updateCurrentEntry({ state: { ...nav.currentEntry.getState(), opsRead: true } });
  }

  function parentPage() {
    const { pathname, search } = location;
    if (pathname === '/ops/payments/' && new URLSearchParams(search).get('source') === 'airbnb') {
      const filters = new URLSearchParams(search);
      if (!filters.has('page')) return pathname;
      filters.delete('page');
      return pathname + '?' + filters;
    }
    if (pathname === '/ops/reservations/new/') return '/ops/reservations/';
    if (pathname.startsWith('/ops/calendar/')) return '/ops/calendar/';
    return search ? pathname : dashboard;
  }

  function previous() {
    if (!nav?.canGoBack) return null;
    const entry = nav.entries()[nav.currentEntry.index - 1];
    if (!entry?.url || !entry.getState()?.opsRead) return null;
    const url = new URL(entry.url);
    return url.origin === location.origin && url.pathname.startsWith('/ops/') &&
      url.href !== location.href ? entry : null;
  }

  function update() {
    const { pathname, search } = location;
    const button = document.querySelector('.v4-back');
    if (!button) return;
    const goBack = previous();
    button.disabled = !goBack && parentPage() === pathname + search && !location.hash;
    button.title = goBack ? 'Back to previous view' :
      button.disabled ? 'No previous view' : parentPage() === dashboard ? 'Back to Command Center' : 'Back to overview';
  }

  document.addEventListener('click', event => {
    if (!event.target.closest('.v4-back')) return;
    const entry = previous();
    if (entry) nav.traverseTo(entry.key);
    else if (window.mladisViews && route.test(parentPage())) visit(new URL(parentPage(), location.href));
    else location.replace(parentPage());
  });
  window.addEventListener('pageshow', update);
  window.addEventListener('load', update);

  // The browser restores the document, but not reliably the nested ledger scrollports.
  const panes = () => document.querySelectorAll('.dashboard-main > main, .ops-data-pane');
  window.addEventListener('pagehide', () => {
    if (!isRead || !document.querySelector('.ops-data-pane')) return;
    const offsets = Array.from(panes(), node => [node.scrollLeft, node.scrollTop]);
    // replaceState here discards the GET marker on multi-step Back.
    if (nav?.currentEntry) nav.updateCurrentEntry({ state: { opsRead: true, opsOffsets: offsets } });
  });
  window.addEventListener('pageshow', () => {
    const offsets = nav?.currentEntry?.getState()?.opsOffsets;
    if (offsets) panes().forEach((pane, index) => {
      if (offsets[index]) pane.scrollTo(...offsets[index]);
    });
  });
  // Only navigate authorized, same-origin workspace reads. Django still owns every response.
  const route = /^\/ops\/(dashboard|reservations(?:\/new)?|calendar(?:\/(?:rooms|analytics|list))?|customers|guests|maintenance|payments|deposits|reports|agent|properties|settings|admin|workboard)\/$/;
  if (!route.test(location.pathname) || !window.mladisViews) return;
  let activePath = location.pathname;
  let pending, lifetime = new AbortController();
  const positions = new Map();
  const scrollports = () => document.querySelectorAll('.dashboard-main > main, .ops-data-pane, .calendar-grid-scroll, .ops-cx-table-wrap, .ops-sl-list');
  const offsets = () => Array.from(scrollports(), node => [node.scrollLeft, node.scrollTop]);
  function initialize() {
    document.querySelectorAll('template[data-ops-init]').forEach(el =>
      window.mladisViews[el.dataset.opsInit](lifetime.signal, visit));
    update();
  }
  initialize();

  function restore(saved) {
    if (!saved) return;
    const apply = () => scrollports().forEach((el, i) => {
      if (saved[i]) el.scrollTo(...saved[i]);
    });
    apply();
    // React data may arrive after the shell. Stop as soon as the operator interacts.
    const observer = new MutationObserver(apply);
    observer.observe(document.body, { subtree: true, childList: true });
    const controller = new AbortController();
    const stop = () => { observer.disconnect(); controller.abort(); };
    for (const event of ['wheel','touchstart','pointerdown','keydown']) {
      window.addEventListener(event, stop, { once: true, signal: controller.signal });
    }
    lifetime.signal.addEventListener('abort', stop, { once: true });
    setTimeout(stop, 2000);
  }

  async function visit(url, back = false) {
    if (url.origin !== location.origin || !route.test(url.pathname)) return;
    pending?.abort();
    pending = new AbortController();
    const { signal } = pending;
    const same = activePath === url.pathname;
    const key = nav?.currentEntry?.key;
    try {
      const response = await fetch(url, { signal, mode: 'same-origin', cache: 'no-store' });
      if (!response.ok || response.redirected || !response.headers.get('content-type')?.includes('text/html')) throw Error();
      const next = new DOMParser().parseFromString(await response.text(), 'text/html');
      const root = next.querySelector('#root[data-ops-module]');
      const shell = next.querySelector('#ops-dashboard-shell');
      if (!root && !shell) throw Error();
      const css = next.querySelector('link[href*="/assets/ops-"]');
      if (css && ![...document.styleSheets].some(sheet => sheet.href === css.href)) {
        await new Promise((ok, fail) => {
          css.onload = ok;
          css.onerror = fail;
          document.head.append(css);
        });
      }
      if (root && !document.getElementById('root')) {
        const module = new URL(root.dataset.opsModule, location.origin);
        if (module.origin !== location.origin || !module.pathname.endsWith('/modern-dashboard/assets/app.js')) throw Error();
        await import(module.href);
      }
      if (signal.aborted) return;
      const saved = offsets();
      if (!back) {
        if (key) positions.set(key, saved);
        if (positions.size > 60) positions.delete(positions.keys().next().value);
        history.pushState({ opsRead: true }, '', url);
      }
      nav?.updateCurrentEntry({state:{ opsRead:true }});
      lifetime.abort();
      lifetime = new AbortController();
      const oldRoot = document.getElementById('root');
      if (oldRoot && !root) window.dispatchEvent(new Event('ops:unmount'));
      activePath = url.pathname;
      document.title = next.title;
      for (const name of ['csrf-token','mladis-ops-user-name','mladis-ops-can-add-booking','mladis-logo-url']) {
        document.querySelector('meta[name="'+name+'"]')?.remove();
        const meta = next.querySelector('meta[name="'+name+'"]');
        if (meta) document.head.append(meta);
      }
      const helpers = [...next.querySelectorAll('script[src]')].filter(el =>
        new URL(el.src).origin === location.origin &&
        /\/bookings\/(guest-gmail|payout-gmail|gmail-pipeline)\.js$/.test(new URL(el.src).pathname));
      next.body.querySelectorAll('script:not([type="application/json"])').forEach(el => el.remove());
      if (oldRoot && root) root.replaceWith(oldRoot);
      document.body.replaceChildren(...next.body.childNodes);
      if (root) window.dispatchEvent(new Event('ops:render'));
      initialize();
      for (const helper of helpers) {
        const script = document.createElement('script');
        script.src = helper.src;
        document.body.append(script);
      }
      const target = document.getElementById(url.hash.slice(1));
      const prior = back ? positions.get(key) : same && !url.searchParams.has('editor') ? saved : null;
      restore(prior);
      if (!document.querySelector('dialog[open]')) {
        (target || document.querySelector('main'))?.focus({preventScroll:true});
        if (target && !back) target.scrollIntoView({block:'nearest'});
      }
    } catch (error) {
      if (signal.aborted) return;
      console.warn('Workspace navigation unavailable', error.name, error.message);
      // Native fallback for expired sign-in, unknown pages or unavailable assets.
      if (back) location.reload();
      else location.assign(url);
    }
  }

  document.addEventListener('click', event => {
    const a = event.target.closest('a[href]');
    if (!a || event.defaultPrevented || event.button || event.ctrlKey || event.metaKey ||
        event.shiftKey || event.altKey || a.target || a.hasAttribute('download') ||
        a.matches('#guest-export, .ops-pay-dl-btn, [href^="#"]')) return;
    const url = new URL(a.href);
    if (url.origin !== location.origin || !route.test(url.pathname) ||
        ['export','download','statement'].some(k => url.searchParams.has(k)) ||
        (activePath === '/ops/maintenance/' && url.pathname === activePath)) return;
    event.preventDefault();
    visit(url);
  });
  document.addEventListener('submit', event => {
    const form = event.target;
    if (event.defaultPrevented || (form.getAttribute('method') || 'get').toLowerCase() !== 'get' || form.hasAttribute('target') ||
        !form.matches('#guest-filters, .ops-pay-toolbar, .ops-sl-list, .ops-sl-filters')) return;
    const url = new URL(form.getAttribute('action') || location.pathname, location.href);
    if (url.origin !== location.origin || !route.test(url.pathname)) return;
    url.search = new URLSearchParams(new FormData(form, event.submitter));
    event.preventDefault();
    visit(url);
  });
  nav?.addEventListener('navigate', event => {
    if (event.navigationType === 'traverse' && nav.currentEntry) positions.set(nav.currentEntry.key, offsets());
  });
  window.addEventListener('popstate', () => {
    if (activePath === location.pathname && (activePath === '/ops/maintenance/' || location.hash === '#guest-search')) return;
    visit(new URL(location.href), true);
  });
})();
