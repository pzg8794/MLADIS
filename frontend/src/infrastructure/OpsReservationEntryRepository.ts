import { ReservationEntryDraft, type EntryAvailability, type ReservationEntryPayload } from '../domain/reservationEntry';
import { HttpClient } from './HttpClient';

export class OpsReservationEntryRepository {
  constructor(private readonly http: HttpClient) {}

  load(): ReservationEntryDraft {
    const element = document.getElementById('mladis-reservation-entry');
    if (!element?.textContent) throw new Error('The reservation form could not be loaded. Reload this page to retry.');
    return new ReservationEntryDraft(JSON.parse(element.textContent) as ReservationEntryPayload);
  }

  async checkAvailability(draft: ReservationEntryDraft): Promise<EntryAvailability> {
    const query = new URLSearchParams({
      slug: draft.property?.slug ?? '',
      check_in: draft.value('check_in'),
      check_out: draft.value('check_out'),
      guests: draft.value('guests'),
    });
    return this.http.get<EntryAvailability>(`${draft.payload.availability_url}?${query}`);
  }
}
