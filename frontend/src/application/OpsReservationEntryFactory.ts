import { OpsReservationEntryRepository } from '../infrastructure/OpsReservationEntryRepository';
import { HttpClient } from '../infrastructure/HttpClient';
import { OpsReservationEntryService } from './OpsReservationEntryService';

export class OpsReservationEntryFactory {
  static create(): OpsReservationEntryService {
    return new OpsReservationEntryService(new OpsReservationEntryRepository(
      new HttpClient({ baseUrl: import.meta.env.VITE_API_BASE_URL ?? '' }),
    ));
  }
}
