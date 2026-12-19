import { OperatorBell } from './OperatorBell';
import { ArrowLeft, CalendarDays, ChevronDown, Menu, Plus, X } from 'lucide-react';
import { Fragment, ReactNode, useEffect, useRef, useState } from 'react';
import { OPS_NAV_ITEMS } from '../opsNavigation';
import { getConfiguredLogoUrl } from '../helpers/brand';
import { opsTheme } from '../theme/opsTheme';

interface DashboardLayoutProps {
  children: ReactNode;
}

function isNavActive(pathname: string, href: string) {
  if (href === '/') return pathname === '/';
  const normalized = href.replace(/\/$/, '');
  return pathname === normalized || pathname.startsWith(`${normalized}/`);
}

export function DashboardLayout({ children }: DashboardLayoutProps) {
  const pathname = window.location.pathname;
  const logoUrl = getConfiguredLogoUrl();
  const currentUserName = document.querySelector<HTMLMetaElement>('meta[name="mladis-ops-user-name"]')?.content || 'Operator';
  const canAddBooking = document.querySelector<HTMLMetaElement>('meta[name="mladis-ops-can-add-booking"]')?.content === 'true';
  const currentUserInitials = currentUserName
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join('')
    .toUpperCase() || 'OP';
  const [sidebarExpanded, setSidebarExpanded] = useState(false);
  const menuToggle = useRef<HTMLButtonElement>(null);
  const sidebar = useRef<HTMLElement>(null);
  const hoverZone = useRef<HTMLDivElement>(null);
  const keyboardFocus = useRef(false);
  const suppressHover = useRef(false);
  const focusFirstLink = useRef(false);

  useEffect(() => {
    if (sidebarExpanded && focusFirstLink.current) {
      focusFirstLink.current = false;
      sidebar.current?.querySelector<HTMLAnchorElement>('nav a')?.focus();
    }
  }, [sidebarExpanded]);

  useEffect(() => {
    const dismiss = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && sidebarExpanded) closeNavigation();
    };
    document.addEventListener('keydown', dismiss);
    return () => document.removeEventListener('keydown', dismiss);
  }, [sidebarExpanded]);

  function closeNavigation() {
    keyboardFocus.current = false;
    suppressHover.current = true;
    setSidebarExpanded(false);
    menuToggle.current?.focus();
  }

  function leaveNavigation(target: EventTarget | null) {
    if (target instanceof Node && (sidebar.current?.contains(target) || hoverZone.current?.contains(target))) return;
    suppressHover.current = false;
    if (keyboardFocus.current && sidebar.current?.contains(document.activeElement)) return;
    setSidebarExpanded(false);
  }

  return (
    <div
      className={`dashboard-shell${pathname.startsWith('/ops/reservations') ? ' is-reservations-workspace' : ''}${sidebarExpanded ? ' is-sidebar-expanded' : ''}`}
      data-theme-reference={opsTheme.referenceName}
      data-sidebar-controlled="true"
      onPointerDown={(event) => {
        if (!sidebar.current?.contains(event.target as Node) && !menuToggle.current?.contains(event.target as Node)) setSidebarExpanded(false);
      }}
    >
      <aside
        ref={sidebar}
        id="ops-main-sidebar"
        className={`modern-admin-sidebar v4-command-sidebar${sidebarExpanded ? ' is-expanded' : ''}`}
        onPointerEnter={(event) => { if (event.pointerType !== 'touch' && !suppressHover.current) setSidebarExpanded(true); }}
        onPointerLeave={(event) => { if (event.pointerType !== 'touch') leaveNavigation(event.relatedTarget); }}
        onPointerDownCapture={() => { keyboardFocus.current = false; }}
        onKeyDownCapture={(event) => { if (event.key === 'Tab') keyboardFocus.current = true; }}
        onFocus={(event) => {
          if (event.target.matches(':focus-visible')) {
            keyboardFocus.current = true;
            setSidebarExpanded(true);
          }
        }}
        onBlur={(event) => {
          if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
            keyboardFocus.current = false;
            if (!event.currentTarget.matches(':hover')) setSidebarExpanded(false);
          }
        }}
      >
        <button className="v4-sidebar-close" type="button" aria-label="Close navigation" title="Close navigation" onClick={closeNavigation}><X size={17} /></button>
        <a className="modern-admin-brand" href="/">
          <img src={logoUrl} alt="MLADIS" />
          <div>
            <strong>{opsTheme.brandTitle}</strong>
            <small>{opsTheme.brandSubtitle}</small>
          </div>
        </a>
        <nav aria-label="Dashboard sections">
          {OPS_NAV_ITEMS.map((item, index) => {
            const Icon = item.iconComponent;
            const isActive = isNavActive(pathname, item.href);
            const showGroup = index === 0 || OPS_NAV_ITEMS[index - 1].group !== item.group;
            return (
              <Fragment key={item.href}>
                {showGroup && item.group && <span className="v4-nav-group">{item.group}</span>}
                <div className="v4-nav-cluster">
                <a className={isActive ? 'is-active' : ''} href={item.href}>
                  <Icon className="modern-admin-rail-icon" aria-hidden="true" size={18} />
                  <span className="modern-admin-nav-label">{item.label}</span>
                  {item.badge && <b className="v4-nav-count">{item.badge}</b>}
                </a>
                </div>
              </Fragment>
            );
          })}
        </nav>
        <div className="v4-sidebar-user">
          <span>{currentUserInitials}</span>
          <div>
            <strong>{currentUserName}</strong>
            <small>Operator</small>
          </div>
          <ChevronDown size={15} />
        </div>
      </aside>
      <div
        ref={hoverZone}
        className="v4-sidebar-hover-zone"
        aria-hidden="true"
        onPointerEnter={(event) => { if (event.pointerType !== 'touch' && !suppressHover.current) setSidebarExpanded(true); }}
        onPointerLeave={(event) => { if (event.pointerType !== 'touch') leaveNavigation(event.relatedTarget); }}
      />
      <div className="dashboard-main">
        <header className="dashboard-topbar v4-commandbar">
          <button
            className="v4-icon-button"
            ref={menuToggle}
            type="button"
            aria-label={sidebarExpanded ? 'Close navigation' : 'Open navigation'}
            aria-controls="ops-main-sidebar"
            aria-expanded={sidebarExpanded}
            onPointerLeave={(event) => { if (event.pointerType !== 'touch') leaveNavigation(event.relatedTarget); }}
            onClick={(event) => {
              suppressHover.current = false;
              keyboardFocus.current = event.detail === 0;
              focusFirstLink.current = event.detail === 0;
              setSidebarExpanded((current) => !current);
            }}
            onKeyDown={(event) => {
              if (event.key === 'ArrowDown') {
                event.preventDefault();
                suppressHover.current = false;
                keyboardFocus.current = true;
                if (sidebarExpanded) sidebar.current?.querySelector<HTMLAnchorElement>('nav a')?.focus();
                else {
                  focusFirstLink.current = true;
                  setSidebarExpanded(true);
                }
              }
            }}
          >
            <Menu size={19} />
          </button>
          <button className="v4-back" type="button" title="Back">
            <ArrowLeft size={18} aria-hidden="true" /> Back
          </button>
          <div className="v4-commandbar__actions">
            {canAddBooking && pathname !== '/ops/reservations/new/' && <a className="v4-new-button" href="/ops/reservations/new/">
              <Plus size={17} />
              New reservation
            </a>}
            <a className="v4-icon-button" href="/ops/calendar/" aria-label="Calendar"><CalendarDays size={18} /></a>
            <OperatorBell />
            <a className="v4-user-menu" href="/accounts/">
              <span>{currentUserInitials}</span>
              <div>
                <strong>{currentUserName}</strong>
                <small>Operator</small>
              </div>
              <ChevronDown size={15} />
            </a>
          </div>
        </header>
        {children}
      </div>
    </div>
  );
}
