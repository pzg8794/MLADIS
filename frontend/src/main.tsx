import React from 'react';
import { flushSync } from 'react-dom';
import ReactDOM from 'react-dom/client';
import { DashboardLayout } from './ui/components/DashboardLayout';
import { DashboardPage } from './ui/pages/DashboardPage';
import { PublicSitePage } from './ui/pages/PublicSitePage';
import { AdminPage } from './ui/pages/AdminPage';
import { OpsBusinessPage } from './ui/pages/OpsBusinessPage';
import { OpsCalendarPage } from './ui/pages/OpsCalendarPage';
import { OpsCustomersPage } from './ui/pages/OpsCustomersPage';
import { OpsDepositsPage } from './ui/pages/OpsDepositsPage';
import { OpsGuestsPage } from './ui/pages/OpsGuestsPage';
import { OpsPaymentsPage } from './ui/pages/OpsPaymentsPage';
import { OpsReportsPage } from './ui/pages/OpsReportsPage';
import { OpsReservationsPage } from './ui/pages/OpsReservationsPage';
import { OpsReservationCreatePage } from './ui/pages/OpsReservationCreatePage';
import { OpsSettingsPage } from './ui/pages/OpsSettingsPage';
import { OpsWorkboardPage } from './ui/pages/OpsWorkboardPage';
import './styles.css';

const pathname = window.location.pathname;
const isOps = pathname.startsWith('/ops/') || pathname.startsWith('/business');

function renderOpsPage(pathname: string) {
  const isOpsAdmin = pathname.startsWith('/ops/admin');
  const isOpsReservations = pathname.startsWith('/ops/reservations');
  const isOpsReports = pathname.startsWith('/ops/reports');
  const isOpsGuests = pathname.startsWith('/ops/guests');
  const isOpsCustomers = pathname.startsWith('/ops/customers');
  const isOpsDeposits = pathname.startsWith('/ops/deposits');
  const isOpsPayments = pathname.startsWith('/ops/payments');
  const isOpsCalendar = pathname.startsWith('/ops/calendar');
  const isOpsSettings = pathname.startsWith('/ops/settings');
  const isOpsWorkboard = pathname.startsWith('/ops/workboard');
  const isBusinessProfile = pathname.startsWith('/business');
  if (isOpsAdmin) return <AdminPage />;
  if (pathname === '/ops/reservations/new/') return <OpsReservationCreatePage />;
  if (isOpsReservations) return <OpsReservationsPage />;
  if (isOpsReports) return <OpsReportsPage />;
  if (isOpsGuests) return <OpsGuestsPage />;
  if (isOpsCustomers) return <OpsCustomersPage />;
  if (isOpsPayments) return <OpsPaymentsPage />;
  if (isOpsDeposits) return <OpsDepositsPage />;
  if (isOpsCalendar) return <OpsCalendarPage />;
  if (isOpsSettings) return <OpsSettingsPage />;
  if (isOpsWorkboard) return <OpsWorkboardPage />;
  if (isBusinessProfile) return <OpsBusinessPage />;
  return <DashboardPage />;
}

let root: ReactDOM.Root | undefined;

export function unmountConsole() {
  root?.unmount();
  root = undefined;
}

export function renderConsole() {
  root ??= ReactDOM.createRoot(document.getElementById('root')!);
  root.render(
    <React.StrictMode>
      <DashboardLayout key={location.pathname}>
        <React.Fragment key={location.search}>{renderOpsPage(location.pathname)}</React.Fragment>
      </DashboardLayout>
    </React.StrictMode>,
  );
}

if (isOps) {
  window.addEventListener('ops:unmount', unmountConsole);
  window.addEventListener('ops:render', () => flushSync(renderConsole));
}

if (document.getElementById('root')) {
  if (isOps) renderConsole();
  else ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><PublicSitePage /></React.StrictMode>);
}
