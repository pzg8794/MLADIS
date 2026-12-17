import type { OpsReportsSnapshot } from '../domain/models';
import {
  ReportChannelRow,
  ReportHeatDay,
  ReportInsight,
  ReportListingShare,
  ReportMetric,
  ReportPeriodSeries,
  ReportStayRow,
  ReportWorkspace,
} from '../domain/reports';
import { createWorkspaceMetadata } from '../domain/workspaceMetadata';
import type { OpsWorkspaceRepository } from './OpsWorkspaceRepository';

const METRIC_SPECS = [
  ['Stay arrivals', 'occupancy', 'green', 'stay'],
  ['Booked nights', 'revenue', 'cyan', 'night'],
  ['Direct requests', 'adr', 'violet', 'booking'],
  ['Visits', 'rating', 'orange', 'visit'],
  ['Agent chats', 'maintenance', 'red', 'agent'],
] as const;
const COLORS = ['#2563eb', '#7c3aed', '#ea580c', '#dc2626', '#64748b'];

function formatDate(iso: string) {
  return new Date(iso + 'T12:00:00').toLocaleDateString('en-US', {month:'short', day:'numeric', year:'numeric'});
}

export class ReportsRepository {
  constructor(private readonly opsRepository: OpsWorkspaceRepository) {}

  fallback(): ReportWorkspace {
    return new ReportWorkspace([], [], [], [], [], [], [], '', 0, null);
  }

  async getWorkspace(query = ''): Promise<ReportWorkspace> {
    const snapshot: OpsReportsSnapshot = await this.opsRepository.getReports(query);
    const rows = (id: string) => {
      const chart = snapshot.charts.find(item => item.id === id);
      if (!chart) throw new Error('Incomplete reports snapshot');
      return chart.rows;
    };
    const metrics = METRIC_SPECS.map(([label, icon, tone, key]) => {
      const metric = snapshot.summaryCards.find(row => row.label === label);
      if (!metric) throw new Error('Missing report summary');
      return new ReportMetric(label, metric.value, metric.caption, icon, tone,
        rows(key + '_timeline').map(r => r.total));
    });
    const series = [['stay','Stay arrivals'], ['booking','Direct requests'], ['visit','Visits']].map(([key, name]) => {
      const current = rows(key + '_timeline');
      const previous = rows('previous_' + key + '_timeline');
      return new ReportPeriodSeries(name, current.map(r => r.total), previous.map(r => r.total),
        current.map(r => r.label), previous.map(r => r.label));
    });
    const statuses = rows('reservation_status_chart');
    const requests = statuses.reduce((n, row) => n + row.total, 0);
    const channels = statuses.map(row => new ReportChannelRow(row.label,
      requests ? Math.round(row.total * 100 / requests) : 0, row.total));

    // Listing charts are aligned by the backend in stable inventory order, not by name or rank.
    const mix = rows('stay_mix');
    const arrivals = mix.reduce((n, row) => n + row.total, 0);
    const listings = mix.map((row, i) => new ReportListingShare(row.label,
      arrivals ? row.total * 100 / arrivals : 0, String(row.total), '', COLORS[i % COLORS.length]));
    const columns = ['stay_direct', 'stay_paid', 'stay_ical', 'stay_mix', 'stay_nights'].map(rows);
    const stays = mix.map((row, i) => new ReportStayRow(row.label, columns.map(column => column[i].total)));
    const nights = rows('night_timeline');
    const peak = Math.max(1, ...nights.map(r => r.total));
    const heatDays = nights.map(row => new ReportHeatDay(row.label, row.total, Math.ceil(5 * row.total / peak)));
    const insights = snapshot.summaryCards.filter(row => ['Calendar coverage','New clients','Feedback entries','Time zone'].includes(row.label))
      .map(row => new ReportInsight(row.label + ': ' + row.value, row.caption,
        row.label === 'Calendar coverage' && row.value.startsWith('Partial') ? 'orange' : 'blue',
        row.label === 'Calendar coverage' ? 'link' : 'trend'));
    return new ReportWorkspace(metrics, series, channels, listings, heatDays, insights, stays,
      formatDate(snapshot.reportSince) + ' - ' + formatDate(snapshot.reportUntil),
      arrivals, snapshot, createWorkspaceMetadata('api'));
  }
}
