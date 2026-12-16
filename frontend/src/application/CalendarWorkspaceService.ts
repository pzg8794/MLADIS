import type { CalendarWorkspace } from '../domain/calendar';
import type {
  CalendarBlockInput,
  CalendarPriceInput,
  CalendarWorkspaceQuery,
  CalendarWorkspaceRepository,
} from '../infrastructure/CalendarWorkspaceRepository';

export class CalendarWorkspaceService {
  constructor(private readonly repository: CalendarWorkspaceRepository) {}

  async loadWorkspace(query: CalendarWorkspaceQuery): Promise<CalendarWorkspace> {
    return this.repository.getWorkspace(query);
  }

  importAirbnb(id: number, link: string) {
    return this.repository.importAirbnb(id, link);
  }

  async updateCalendars(stays: readonly { id: number; isConfigured: boolean }[]) {
    const result = new Map<number, string>();
    // Separate requests keep one unavailable feed from rolling back another stay.
    for (const stay of stays) {
      if (!stay.isConfigured || result.has(stay.id)) continue;
      try {
        const { count } = await this.importAirbnb(stay.id, '');
        result.set(stay.id, `Updated: ${count} unavailable date ${count === 1 ? 'range' : 'ranges'}.`);
      } catch {
        result.set(stay.id, 'Update not confirmed. Check the calendar and retry.');
      }
    }
    return result;
  }

  async createCalendarBlock(input: CalendarBlockInput): Promise<void> {
    return this.repository.createBlock(input);
  }

  async deleteCalendarBlock(id: number): Promise<void> {
    return this.repository.deleteBlock(id);
  }

  async createCalendarPrice(input: CalendarPriceInput): Promise<void> {
    return this.repository.createPrice(input);
  }

  async deleteCalendarPrice(id: number): Promise<void> {
    return this.repository.deletePrice(id);
  }
}
