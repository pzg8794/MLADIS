import type { OpsReportsSnapshot } from './models';
import { createWorkspaceMetadata, WorkspaceObjectMetadata } from './workspaceMetadata';

export type ReportMetricTone = 'green' | 'cyan' | 'violet' | 'orange' | 'red';
export type ReportInsightTone = 'green' | 'blue' | 'orange';

export class ReportMetric {
  constructor(
    public readonly label: string,
    public readonly value: string,
    public readonly delta: string,
    public readonly iconKey: 'revenue' | 'occupancy' | 'adr' | 'rating' | 'maintenance',
    public readonly tone: ReportMetricTone,
    public readonly spark: number[],
  ) {}
}

export class ReportPeriodSeries {
  constructor(
    public readonly title: string,
    public readonly current: number[],
    public readonly previous: number[],
    public readonly labels: string[],
    public readonly priorLabels: string[],
  ) {}
}

export class ReportChannelRow {
  constructor(
    public readonly label: string,
    public readonly pct: number,
    public readonly bookings: number,
  ) {}
}

export class ReportListingShare {
  constructor(
    public readonly label: string,
    public readonly pct: number,
    public readonly amount: string,
    public readonly toneClass: string,
    public readonly color: string,
  ) {}
}

export class ReportHeatDay {
  constructor(
    public readonly date: string,
    public readonly count: number,
    public readonly intensity: number,
  ) {}
}

export class ReportInsight {
  constructor(
    public readonly title: string,
    public readonly body: string,
    public readonly tone: ReportInsightTone,
    public readonly iconKey: 'trend' | 'link' | 'warning',
  ) {}
}

export class ReportStayRow {
  constructor(
    public readonly listing: string,
    public readonly totals: number[],
  ) {}
}

export class ReportWorkspace {
  constructor(
    public readonly metrics: ReportMetric[],
    public readonly series: ReportPeriodSeries[],
    public readonly channels: ReportChannelRow[],
    public readonly listings: ReportListingShare[],
    public readonly heatDays: ReportHeatDay[],
    public readonly insights: ReportInsight[],
    public readonly stays: ReportStayRow[],
    public readonly dateRangeLabel: string,
    public readonly listingTotal: number,
    public readonly sourceSnapshot: OpsReportsSnapshot | null,
    public readonly metadata: WorkspaceObjectMetadata = createWorkspaceMetadata('fallback'),
  ) {}

  exportFile(format: 'csv' | 'json') {
    const source = this.sourceSnapshot;
    if (!source) throw new Error('Report unavailable');
    if (format === 'json') return new Blob([JSON.stringify({
      report_since: source.reportSince, report_until: source.reportUntil,
      summary_cards: source.summaryCards, charts: source.charts.map(({maxTotal, ...chart}) => ({ ...chart, max_total: maxTotal })),
      calendar_url: source.calendarUrl, legacy_url: source.legacyUrl,
    }, null, 2)], {type: 'application/json'});

    const quote = (v: string | number) => {
      const value = String(v);
      const safe = /^[\s\uFEFF]*[=+@-]/.test(value) ? "'" + value : value;
      return '"' + safe.replace(/"/g, '""') + '"';
    };
    const rows = [
      ['Section', 'Label', 'Value', 'Notes'],
      ['Period', 'Start', source.reportSince, 'Inclusive'],
      ['Period', 'End', source.reportUntil, 'Inclusive'],
      ...source.summaryCards.map(m => ['Summary', m.label, m.value, m.caption]),
      ...source.charts.flatMap(c => c.rows.map(r => [c.title, r.label, r.total, c.id])),
    ];
    return new Blob(['\uFEFF' + rows.map(row => row.map(quote).join(',')).join('\r\n')], {type:'text/csv;charset=utf-8'});
  }

  get source() {
    return this.metadata.source;
  }
}
