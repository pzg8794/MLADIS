import { ReservationEntryDraft } from '../domain/reservationEntry';
import { OpsReservationEntryRepository } from '../infrastructure/OpsReservationEntryRepository';

export class OpsReservationEntryService {
  constructor(private readonly repository: OpsReservationEntryRepository) {}

  load(): ReservationEntryDraft {
    return this.repository.load();
  }

  async checkAvailability(draft: ReservationEntryDraft) {
    if (!draft.property || !draft.dates.nights || !draft.value('guests')) {
      throw new Error('Choose a property, check-in, check-out and guest count before checking dates.');
    }
    try {
      return await this.repository.checkAvailability(draft);
    } catch {
      throw new Error('Could not verify these dates. Check the future date range and guest count, then retry. Availability is rechecked when you create the request.');
    }
  }
}
