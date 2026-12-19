// View initializers for Django-rendered console pages. The shell owns their lifetime.
window.mladisViews = {};

window.mladisViews.base_ops = (signal, navigate) => {
  (() => {
    const shell = document.getElementById("ops-dashboard-shell");
    const sidebar = document.getElementById("main-sidebar");
    const hoverZone = document.getElementById("v4-sidebar-hover-zone");
    if (!shell || !sidebar || !hoverZone) return;

    const toggle = document.getElementById("ops-sidebar-toggle");
    let keyboardFocus = false;
    let suppressHover = false;
    const setExpanded = (expanded) => {
      shell.classList.toggle("is-sidebar-expanded", expanded);
      sidebar.classList.toggle("is-expanded", expanded);
      toggle.setAttribute("aria-expanded", String(expanded));
      toggle.setAttribute("aria-label", expanded ? "Close navigation" : "Open navigation");
    };
    const reveal = (event) => { if (event.pointerType !== "touch" && !suppressHover) setExpanded(true); };
    const leave = (event) => {
      if (event.pointerType === "touch") return;
      if (event.relatedTarget instanceof Node && (sidebar.contains(event.relatedTarget) || hoverZone.contains(event.relatedTarget))) return;
      suppressHover = false;
      if (keyboardFocus && sidebar.contains(document.activeElement)) return;
      setExpanded(false);
    };

    window.mladisOpsSidebarToggle = () => {
      suppressHover = false;
      setExpanded(!sidebar.classList.contains("is-expanded"));
    };

    hoverZone.addEventListener("pointerenter", reveal);
    hoverZone.addEventListener("pointerleave", leave);
    sidebar.addEventListener("pointerenter", reveal);
    sidebar.addEventListener("pointerleave", leave);
    sidebar.addEventListener("pointerdown", () => { keyboardFocus = false; });
    sidebar.addEventListener("focusin", (event) => {
      if (event.target.matches(":focus-visible")) { keyboardFocus = true; setExpanded(true); }
    });
    sidebar.addEventListener("focusout", (event) => {
      if (!sidebar.contains(event.relatedTarget)) {
        keyboardFocus = false;
        if (!sidebar.matches(":hover")) setExpanded(false);
      }
    });
    toggle.addEventListener("pointerleave", leave);
    toggle.addEventListener("keydown", (event) => {
      if (["Enter", " ", "ArrowDown"].includes(event.key)) {
        event.preventDefault();
        suppressHover = false;
        keyboardFocus = true;
        setExpanded(true);
        sidebar.querySelector("nav a")?.focus();
      }
    });
    document.addEventListener("pointerdown", (event) => {
      if (!sidebar.contains(event.target) && !toggle.contains(event.target)) setExpanded(false);
    }, { signal });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Tab" && sidebar.contains(document.activeElement)) keyboardFocus = true;
      if (event.key === "Escape" && sidebar.classList.contains("is-expanded")) {
        keyboardFocus = false;
        suppressHover = true;
        setExpanded(false);
        toggle.focus();
      }
    }, { signal });
  })();
};

window.mladisViews.stays = (signal, navigate) => {
  const propertyList = document.querySelector(".ops-sl-list");
  function updateComparison() {
    const button = propertyList.querySelector("button");
    if (button) button.disabled = propertyList.querySelectorAll(":checked").length < 2;
  }
  propertyList.addEventListener("change", updateComparison);
  window.addEventListener("pageshow", updateComparison, { signal });
};

window.mladisViews.payments = (signal, navigate) => {
  const payoutSize = document.querySelector('.ops-pay-payouts select[name="page_size"]');
  payoutSize?.addEventListener('change', () => payoutSize.form.requestSubmit());
};

window.mladisViews.payments1 = (signal, navigate) => {
  const filterToggle = document.getElementById('payment-filter-toggle');
  filterToggle.addEventListener('click', () => {
    filterToggle.setAttribute('aria-expanded', filterToggle.getAttribute('aria-expanded') !== 'true');
  });
  const payAll = document.querySelector('.ops-pay-table thead input');
  const payChecks = [...document.querySelectorAll('.ops-pay-row input[type=checkbox]')];
  const exportPayments = document.querySelector('#export-payments');
  function updatePaymentSelection() {
    const count = payChecks.filter(input => input.checked).length;
    payAll.disabled = !payChecks.length;
    payAll.checked = !!count && count === payChecks.length;
    payAll.indeterminate = !!count && !payAll.checked;
    exportPayments.disabled = !count;
    exportPayments.textContent = count ? 'Export selected (' + count + ')' : 'Export selected';
  }
  payAll.addEventListener('change', () => {
    payChecks.forEach(input => input.checked = payAll.checked);
    updatePaymentSelection();
  });
  payChecks.forEach(input => input.addEventListener('change', updatePaymentSelection));
  window.addEventListener('pageshow', updatePaymentSelection, { signal });
  exportPayments.addEventListener('click', () => {
    const rows = payChecks.filter(input => input.checked).map(input => input.closest('tr'));
    if (!rows.length) return;
    const cells = row => [...row.querySelectorAll('td[data-label]:not(.ops-pay-invoice-cell)')];
    const fields = [cells(rows[0]).map(td => td.dataset.label), ...rows.map(row =>
      cells(row).map(td => td.innerText.replace(/\s+/g, ' ').trim()))];
    const quote = value => '"' + value.replace(/^[=+@-]/, "'$&").replaceAll('"', '""') + '"';
    const csv = fields.map(row => row.map(quote).join(',')).join('\r\n');
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([csv], {type: 'text/csv;charset=utf-8'}));
    link.download = 'payments-selected.csv';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  });
  document.querySelectorAll("[data-payment-toggle-url]").forEach((row) => {
    row.addEventListener("click", (event) => {
      if (event.target.closest("a, button, input, label, select, textarea")) return;
      navigate(new URL(row.dataset.paymentToggleUrl, location.href));
    });
  });
};

window.mladisViews.customers = (signal, navigate) => {
  (function () {
    const root = document.querySelector('.ops-cx-page');
    const table = root.querySelector('.ops-cx-table');
    if (!table) return;
    table.addEventListener('click', event => {
      const row = event.target.closest('tr[data-url]');
      if (row && !event.target.closest('input, a, button, label') && !window.getSelection().toString()) {
        navigate(new URL(row.dataset.url, location.href));
      }
    });
    const all = table.querySelector('.ops-cx-check-all');
    const rows = [...table.querySelectorAll('.ops-cx-check')];
    const download = root.querySelector('#guest-export');
    const url = new URL(download.href);
    all.disabled = !rows.length;
    function updateSelection() {
      const checked = rows.filter(input => input.checked);
      all.checked = checked.length > 0 && checked.length === rows.length;
      all.indeterminate = checked.length > 0 && !all.checked;
      url.searchParams.delete('selected');
      checked.forEach(input => url.searchParams.append('selected', input.value));
      download.href = url.href;
      download.textContent = checked.length ? 'Export (' + checked.length + ')' : 'Export';
    }
    table.addEventListener('change', event => {
      if (event.target === all) rows.forEach(input => input.checked = all.checked);
      updateSelection();
    });
    window.addEventListener('pageshow', updateSelection, { signal });
    const sidebar = root.querySelector('.ops-cx-agent--sidebar');
    if (!sidebar) return;
    const tabs = root.querySelectorAll('[data-tab]');
    function select(tab) {
      tabs.forEach(button => {
        button.setAttribute('aria-pressed', String(button === tab));
        document.getElementById(button.getAttribute('aria-controls')).hidden = button !== tab;
      });
    }
    tabs.forEach(button => button.addEventListener('click', () => select(button)));
    let pinned = false;
    const close = () => { pinned = false; sidebar.classList.remove('agent-open'); };
    const open = () => sidebar.classList.add('agent-open');
    sidebar.addEventListener('mouseenter', open);
    sidebar.addEventListener('mouseleave', () => { if (!pinned && !sidebar.matches(':focus-within')) close(); });
    document.addEventListener('click', event => {
      if (event.target.closest('[data-tab="messages"], #guest-body')) {
        pinned = true;
        open();
      } else if (!sidebar.contains(event.target)) close();
    }, { signal });
    sidebar.addEventListener('focusin', open);
    sidebar.addEventListener('focusout', e => { if (!sidebar.contains(e.relatedTarget)) close(); });
    sidebar.addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
    sidebar.addEventListener('click', e => {
      if (e.target.closest('a')) {
        root.querySelector('#guest-links').open = true;
        close();
      }
    });

    const thread = root.querySelector('#guest-thread');
    function filterThread() {
      const id = thread?.selectedOptions[0].dataset.stay;
      root.querySelectorAll('[data-thread-stay]').forEach(row => {
        row.style.display = id && id !== row.dataset.threadStay ? 'none' : '';
      });
      root.querySelectorAll('#guest-notice-time [data-stay]').forEach(option => {
        option.disabled = option.hidden = !!id && id !== option.dataset.stay;
      });
    }
    thread?.addEventListener('change', filterThread);
    const form = root.querySelector('.ops-cx-compose');
    if (!form) return;
    const body = form.elements.body;
    const status = form.querySelector('[role=status]');
    const dialog = form.querySelector('dialog');
    const channel = form.elements.channel;
    const recipient = form.querySelector('label[for="guest-body"]');
    const review = form.querySelector('[data-review]');
    const send = dialog.querySelector('[data-send]');
    const consent = dialog.querySelector('[data-consent]');
    const handoff = dialog.querySelector('[data-handoff]');
    const conversationLink = handoff.querySelector('[data-open]');
    const result = handoff.querySelector('[role=status]');
    const mobile = () => !!channel && channel.value !== 'email';
    const label = () => channel?.selectedOptions[0].textContent || 'Email';
    function updateChannel() {
      recipient.textContent = label() + ' to ' + (mobile() ? recipient.dataset.phone : recipient.dataset.email);
      review.textContent = 'Review ' + label();
      form.querySelector('[data-draft]').hidden = mobile();
      status.textContent = '';
    }
    channel?.addEventListener('change', updateChannel);
    updateChannel();
    const portal = dialog.querySelector('[data-portal-send]');
    const timing = dialog.querySelector('#guest-notice-time');
    const enabled = () => mobile() && channel.selectedOptions[0].dataset.enabled.split(',').includes(channel.value);
    function refreshDelivery() {
      send.disabled = !consent.checked || !!timing.value;
      portal.disabled = !enabled() || !consent.checked;
      portal.textContent = timing.value ? 'Schedule on confirmation' : 'Send now through MLADIS';
      dialog.querySelector('[data-timing]').hidden = !timing.querySelector('[data-stay]:not(:disabled)');
      dialog.querySelector('[data-route-note]').textContent = !enabled()
        ? 'Portal delivery is off. Manual preparation does not send a message.'
        : timing.value ? 'One message after this reservation is confirmed. No automatic retries.'
        : 'Send now contacts this guest directly. Manual preparation does not send.';
    }
    timing.onchange = () => { consent.checked = false; refreshDelivery(); };
    consent.onchange = refreshDelivery;
    portal.onclick = () => submitMessage(true, timing.value ? 'schedule' : 'send');
    handoff.querySelector('[data-copy]').onclick = async () => {
      try {
        await navigator.clipboard.writeText(dialog.querySelector('p').textContent);
        result.textContent = 'Copied. Paste into the conversation and review before sending.';
      } catch {
        result.textContent = 'Select and copy the message above manually.';
      }
    };
    sidebar.querySelectorAll('button').forEach(button => button.addEventListener('click', () => {
      select(tabs[0]);
      if (button.hasAttribute('data-suggest')) {
        const suggestion = sidebar.querySelector('.ops-cx-agent-note').textContent.trim();
        if (!body.value.includes(suggestion)) body.value = [body.value, suggestion].filter(Boolean).join('\n');
      }
      body.focus();
      close();
    }));
    form.addEventListener('submit', event => {
      event.preventDefault();
      if (!body.value.trim() || body.readOnly) return;
      dialog.querySelector('h3').textContent = (mobile() ? 'Prepare ' : 'Send ') + recipient.textContent + '?';
      if (thread?.value) dialog.querySelector('h3').textContent += ' ' + thread.selectedOptions[0].textContent;
      dialog.querySelector('[data-mobile-review]').hidden = !mobile();
      consent.checked = false;
      timing.value = '';
      if (mobile()) refreshDelivery();
      send.disabled = mobile();
      send.hidden = false;
      send.textContent = mobile() ? 'Prepare manually' : 'Confirm send';
      handoff.hidden = true;
      conversationLink.removeAttribute('href');
      dialog.querySelector('[data-cancel]').textContent = 'Cancel';
      dialog.querySelector('p').textContent = body.value;
      dialog.showModal();
    });
    dialog.querySelector('[data-cancel]').onclick = () => dialog.close();
    form.querySelector('[data-draft]').onclick = () => submitMessage(false);
    dialog.querySelector('[data-send]').onclick = () => submitMessage(true);
    async function submitMessage(confirmed, action) {
      if (!form.reportValidity() || body.readOnly) return;
      if (confirmed && body.value !== dialog.querySelector('p').textContent) return;
      const phoneRoute = mobile();
      if (action && (!enabled() || portal.disabled)) return;
      if (phoneRoute && (!confirmed || !consent.checked)) return;
      if (!phoneRoute || action) dialog.close();
      if (channel) channel.disabled = true;
      body.readOnly = true;
      form.querySelectorAll('button').forEach(button => button.disabled = true);
      status.textContent = action === 'schedule' ? 'Scheduling...' : phoneRoute && !action ? 'Preparing...' :
        confirmed ? 'Sending...' : 'Saving...';
      try {
        const response = await fetch(form.action, {
          method: 'POST', mode: 'same-origin', redirect: 'error',
          headers: {'Content-Type': 'application/json', 'X-CSRFToken': form.elements.csrfmiddlewaretoken.value},
          body: JSON.stringify({body: body.value, confirmed, version: body.dataset.version, action, thread: thread?.value,
            reservation_binding: action === 'schedule' ? timing.value : undefined,
            channel: channel?.value || 'email', consent: phoneRoute && consent.checked})
        });
        const data = await response.json();
        if (!response.ok || !data.ok) {
          dialog.close();
          status.textContent = Object.values(data.errors || {}).flat().join(' ') || 'Request failed.';
          return;
        }
        if (action) {
          const outcome = data.message.status;
          status.textContent = ({
            scheduled: 'Scheduled for reservation confirmation.',
            accepted: 'Provider accepted the message. Delivery is not yet confirmed.',
            rejected: 'Provider rejected the message. Not sent.',
          })[outcome] || 'Delivery unknown. Check the provider before retrying.';
          if (outcome === 'accepted' || outcome === 'scheduled') body.value = '';
        } else if (phoneRoute) {
          const {phone, channel: route, status: outcome} = data.message;
          if (outcome !== 'prepared' || route !== channel.value || phone !== recipient.dataset.phone ||
              !/^\+[1-9]\d{7,14}$/.test(phone)) throw Error('Recipient changed');
          conversationLink.href = route === 'sms' ? 'sms:' + phone : 'https://wa.me/' + phone.slice(1);
          conversationLink.textContent = 'Open ' + label();
          result.textContent = 'Not sent. Copy the message and open the conversation.';
          handoff.hidden = false;
          dialog.querySelector('[data-mobile-review]').hidden = true;
          dialog.querySelector('[data-cancel]').textContent = 'Done';
          send.hidden = true;
          status.textContent = label() + ' prepared. Delivery not verified.';
        } else {
          if (confirmed) body.value = '';
          status.textContent = confirmed ? 'Email accepted by the mail service.' : 'Draft saved for this session.';
        }
        const record = document.createElement('p');
        record.textContent = status.textContent + ' ' + data.message.timestamp;
        const stay = action === 'schedule' ? timing.selectedOptions[0].dataset.stay : thread?.selectedOptions[0].dataset.stay;
        if (stay && confirmed && (action || !phoneRoute)) {
          const bubble = document.createElement('p');
          bubble.dataset.threadStay = stay;
          bubble.textContent = '#' + stay + ' · ' + label() + ' · ' + record.textContent + ' ' + dialog.querySelector('p').textContent;
          root.querySelector('.ops-cx-thread').prepend(bubble);
          filterThread();
        }
        root.querySelector('#guest-activity').prepend(record);
      } catch {
        dialog.close();
        status.textContent = phoneRoute && !action ? 'Not sent. Reopen this guest and review the number.' :
          'Result unknown. Check the activity log before retrying.';
      } finally {
        if (channel) channel.disabled = false;
        body.readOnly = false;
        form.querySelectorAll('button').forEach(button => button.disabled = false);
      }
    }
  }());
};

window.mladisViews.maintenance = (lifetime, navigate) => {
  (() => {
    const byId = id => document.getElementById(id);
    const page = document.querySelector('main.ops-mnt-page');
    const modified = e => e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey;
    const listKey = url => {
      const query = new URLSearchParams(url.search);
      for (const name of ['feature', 'work_order']) query.delete(name);
      return query.toString();
    };
    const positions = new Map();
    let rendered = new URL(location.href);
    let request, saving = false, panelHistory, cancelPanel, dispose;
    const push = href => {
      history.pushState({ maintenance: true }, '', href);
      rendered = new URL(location.href);
      window.navigation?.updateCurrentEntry({ state: { opsRead: true } });
    };
    const stopRequest = () => {
      request?.abort();
      page.removeAttribute('aria-busy');
      byId('maintenance-error')?.remove();
    };

    // Render Django's next view in one swap. Keep the last usable view while waiting.
    async function visit(url, { back = false, form = null } = {}) {
      stopRequest();
      cancelPanel?.();
      request = new AbortController();
      const { signal } = request;
      const submit = form?.querySelector('footer button');
      if (submit) {
        saving = true;
        submit.disabled = true;
      }
      page.setAttribute('aria-busy', 'true');
      try {
        const options = form ? { method: 'POST', body: new FormData(form) } : {};
        const response = await fetch(url, { ...options, signal, cache: 'no-store', mode: 'same-origin' });
        const destination = response.redirected ? new URL(response.url) : url;
        if (destination.pathname !== location.pathname ||
            (!response.ok && !(form && [422, 409].includes(response.status)))) throw Error();
        const fragment = document.createElement('template');
        fragment.innerHTML = await response.text();
        if (signal.aborted) return;
        const next = fragment.content.querySelector('main.ops-mnt-page');
        if (!next?.querySelector('#work-orders, #editor, .ops-mnt-document')) throw Error();

        const table = page.querySelector('.ops-mnt-table-shell');
        const tabs = page.querySelector('.ops-mnt-tabs');
        if (table) {
          positions.set(listKey(rendered), [page.scrollTop, table.scrollTop, table.scrollLeft, tabs.scrollLeft]);
          if (positions.size > 40) positions.delete(positions.keys().next().value);
        }
        if (!back && (!form || response.redirected)) push(destination);
        dispose?.();
        panelHistory = cancelPanel = dispose = null;
        page.replaceChildren(...next.childNodes);
        rendered = destination;
        mount();
        const list = page.querySelector('.ops-mnt-table-shell');
        const offsets = list && (back || !table) && positions.get(listKey(rendered));
        if (offsets) page.scrollTop = offsets[0];
        else if (!list || !table) page.scrollTop = 0;
        if (list) {
          if (offsets) list.scrollTo(offsets[2], offsets[1]);
          page.querySelector('.ops-mnt-tabs').scrollLeft = offsets ? offsets[3] : tabs?.scrollLeft || 0;
        }
        if (!byId('order-drawer')?.open) {
          const anchor = ['#suggest', '#id_photos'].includes(destination.hash) && byId(destination.hash.slice(1));
          if (anchor) anchor.focus();
          else (page.querySelector('[aria-invalid=true], .ops-mnt-tabs .is-active') || page).focus({ preventScroll: true });
        }
      } catch {
        if (signal.aborted) return;
        const alert = document.createElement('div');
        alert.id = 'maintenance-error';
        alert.setAttribute('role', 'alert');
        alert.textContent = form ? 'Save not confirmed. Check the order before retrying.' :
          'Could not load this view. Check your connection and try again.';
        (page.querySelector('dialog[open]') || page).prepend(alert);
        alert.scrollIntoView({block: 'nearest'});
        if (back) history.replaceState(null, '', rendered);
      } finally {
        if (submit) {
          saving = false;
          submit.disabled = false;
        }
        if (!signal.aborted) page.removeAttribute('aria-busy');
      }
    }

    page.addEventListener('click', e => {
      const a = e.target.closest('a[href]');
      if (e.defaultPrevented || modified(e) || !a || a.target || a.hasAttribute('download') || a.closest('#order-error')) return;
      const url = new URL(a.href);
      if (url.origin !== location.origin || url.pathname !== location.pathname ||
          url.searchParams.has('photo') || url.searchParams.has('export')) return;
      e.preventDefault();
      if (!saving) visit(url);
    });
    page.addEventListener('submit', e => {
      const form = e.target;
      if (!['filters', 'editor'].includes(form.id)) return;
      e.preventDefault();
      if (saving) return;
      if (form.id === 'editor') return visit(rendered, { form });
      const url = new URL(location.pathname, location.origin);
      url.search = new URLSearchParams(new FormData(form));
      visit(url);
    });
    lifetime.addEventListener('abort', () => { stopRequest(); dispose?.(); });
    window.addEventListener('popstate', () => {
      if (location.pathname !== rendered.pathname) return;
      const url = new URL(location.href);
      if (panelHistory && listKey(rendered) === listKey(url)) {
        stopRequest();
        rendered = url;
        panelHistory(url.searchParams);
      } else visit(url, { back: true });
    }, { signal: lifetime });

    function mount() {
      const editor = byId('editor');
      byId('print')?.addEventListener('click', () => window.print());
      if (editor) {
        const items = JSON.parse(byId('booking-items').textContent);
        const stay = byId('id_item'), booking = byId('id_booking');
        const sync = () => {
          for (const option of booking.options) {
            option.hidden = option.disabled = !!option.value && String(items[option.value]) !== stay.value;
          }
          if (booking.selectedOptions[0]?.disabled) booking.value = '';
        };
        stay.addEventListener('change', sync);
        sync();
        let urls = [];
        dispose = () => urls.forEach(url => URL.revokeObjectURL(url));
        byId('id_photos').addEventListener('change', event => {
          urls.forEach(url => URL.revokeObjectURL(url));
          urls = [];
          byId('preview').querySelectorAll('[data-new]').forEach(img => img.remove());
          for (const file of event.target.files) {
            const img = new Image();
            img.src = URL.createObjectURL(file);
            urls.push(img.src);
            img.alt = file.name;
            img.dataset.new = 'true';
            byId('preview').append(img);
          }
        });
        const suggest = byId('suggest');
        suggest?.addEventListener('click', async () => {
          if (!confirm('Send saved pictures and work notes to the configured AI service for a draft?')) return;
          const panel = byId('suggestion'), use = panel.querySelector('button'), text = panel.querySelector('p');
          suggest.disabled = true;
          panel.hidden = false;
          use.hidden = true;
          text.textContent = 'Preparing draft…';
          try {
            const url = new URL(location.href);
            url.searchParams.set('preview', '1');
            const response = await fetch(url, {method: 'POST', headers: {'X-CSRFToken': editor.elements.csrfmiddlewaretoken.value}});
            const data = await response.json();
            text.textContent = data.description || data.error || 'Draft unavailable.';
            use.hidden = !data.description;
            use.onclick = () => {
              if (byId('id_description').value && !confirm('Replace the current description with this draft?')) return;
              byId('id_description').value = data.description;
              if (byId('id_use_ai_description')) byId('id_use_ai_description').checked = false;
              panel.hidden = true;
            };
          } catch { text.textContent = 'Draft unavailable. Your edits have been kept.'; }
          finally { suggest.disabled = false; }
        });
        return;
      }
      const filters = byId('filters');
      if (!filters) return;
      const toggle = byId('toggle');
      toggle.setAttribute('aria-expanded', !filters.hidden);
      toggle.onclick = () => {
        filters.hidden = !filters.hidden;
        toggle.setAttribute('aria-expanded', !filters.hidden);
        if (!filters.hidden) filters.elements.q.focus();
      };
      const drawer = byId('order-drawer');
      if (drawer.showModal) {
        const rows = [...document.querySelectorAll('[data-work-order-url]')];
        const error = byId('order-error');
        const workspace = drawer.closest('.ops-mnt-workspace');
        workspace.classList.add('ops-mnt-workspace--no-detail');
        let pending, selected;
        const cancel = () => {
          pending?.abort();
          error.hidden = true;
          workspace.removeAttribute('aria-busy');
        };
        const close = () => {
          cancel();
          if (!drawer.open) return;
          drawer.close();
          drawer.replaceChildren();
          selected?.classList.remove('is-selected');
          selected?.querySelector('.ops-mnt-row-open').focus({ preventScroll: true });
        };
        const show = detail => {
          const index = rows.findIndex(row => row.dataset.id === detail.dataset.id);
          selected = rows[index];
          rows.forEach(row => row.classList.toggle('is-selected', row === selected));
          detail.querySelectorAll('[data-step]').forEach(button => {
            button.hidden = !selected || rows.length < 2;
            button.disabled = !rows[index + Number(button.dataset.step)];
          });
          drawer.replaceChildren(detail);
          if (!drawer.open) drawer.showModal();
          drawer.scrollTop = 0;
          detail.focus({ preventScroll: true });
        };
        const open = async (href, addHistory = true) => {
          stopRequest();
          cancel();
          const url = new URL(href, location.href);
          url.searchParams.set('panel', '1');
          pending = new AbortController();
          const { signal } = pending;
          workspace.setAttribute('aria-busy', 'true');
          try {
            const response = await fetch(url, { signal, cache: 'no-store', redirect: 'error' });
            if (!response.ok) throw Error();
            const fragment = document.createElement('template');
            fragment.innerHTML = await response.text();
            if (signal.aborted) return;
            const detail = fragment.content.querySelector('#order-detail');
            if (!detail) throw Error();
            if (addHistory) push(href);
            show(detail);
          } catch {
            if (signal.aborted) return;
            close();
            error.querySelector('a').href = href;
            error.hidden = false;
            error.querySelector('a').focus();
          } finally {
            if (!signal.aborted) workspace.removeAttribute('aria-busy');
          }
        };
        const dismiss = () => {
          const href = drawer.querySelector('.ops-mnt-detail-icons a').href;
          stopRequest();
          close();
          push(href);
        };
        cancelPanel = cancel;
        dispose = close;
        rows.forEach(row => {
          row.querySelectorAll('.ops-mnt-cell-link').forEach(a => {
            a.href = row.dataset.workOrderUrl;
            a.setAttribute('aria-haspopup', 'dialog');
          });
          row.onclick = e => {
            if (modified(e) || e.target.closest('input,button,label')) return;
            e.preventDefault();
            open(row.dataset.workOrderUrl);
          };
        });
        drawer.addEventListener('cancel', e => { e.preventDefault(); dismiss(); });
        drawer.onclick = e => {
          if (modified(e)) return;
          if (e.target === drawer || e.target.closest('.ops-mnt-detail-icons a')) {
            e.preventDefault();
            dismiss();
          } else if (e.target.closest('[data-step]')) {
            const step = Number(e.target.closest('[data-step]').dataset.step);
            open(rows[rows.indexOf(selected) + step].dataset.workOrderUrl);
          }
        };
        panelHistory = params => {
          if (params.has('feature') || params.has('work_order')) open(location.href, false);
          else close();
        };
        if (byId('order-detail')) show(byId('order-detail'));
      }
      const all = byId('select-all'), boxes = [...document.querySelectorAll('input[name=chosen]')];
      const update = () => {
        const count = boxes.filter(box => box.checked).length;
        all.checked = !!count && count === boxes.length;
        all.indeterminate = !!count && count < boxes.length;
        byId('picked').textContent = count ? ' (' + count + ')' : '';
      };
      all.onchange = () => { boxes.forEach(box => box.checked = all.checked); update(); };
      boxes.forEach(box => box.onchange = update);
      update();
      window.addEventListener('pageshow', update, { signal: lifetime });
      const closePanel = dispose;
      dispose = () => {
        closePanel?.();
        window.removeEventListener('pageshow', update);
      };
    }
    mount();
  })();
};
