// Both console shells share a per-tab history. Never replay POSTs or leave the console.
(() => {
  const dashboard = '/ops/dashboard/';
  const { pathname, search } = location;
  const nav = window.navigation;
  const isRead = document.currentScript.dataset.method === 'GET';
  if (isRead && nav?.currentEntry) {
    nav.updateCurrentEntry({ state: { ...nav.currentEntry.getState(), opsRead: true } });
  }

  function parentPage() {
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
})();
