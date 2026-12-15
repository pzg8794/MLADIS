import { ReservationDates } from './reservations';

export type ReservationEntryField = 'item' | 'guest_name' | 'email' | 'phone' | 'check_in' | 'check_out' | 'guests' | 'coupon_code' | 'is_admin_test' | 'message';
export interface EntryFieldState {
  label: string;
  required: boolean;
  value: string | boolean;
  errors: string[];
  max_length: number | null;
}
export interface EntryProperty {
  id: string;
  name: string;
  slug: string;
  max_guests: number;
  bedrooms: number | null;
  location: string;
}
export interface ReservationEntryPayload {
  fields: Record<ReservationEntryField, EntryFieldState>;
  properties: EntryProperty[];
  errors: string[];
  min_date: string;
  submit_url: string;
  cancel_url: string;
  availability_url: string;
}
export interface EntryAvailability {
  availability_status: 'confirmation_required' | 'unavailable';
  message: string;
}

/** Unsaved form intent, not another persisted Reservation or pricing model. */
export class ReservationEntryDraft {
  constructor(public readonly payload: ReservationEntryPayload) {}

  value(name: ReservationEntryField): string {
    return String(this.payload.fields[name]?.value ?? '');
  }

  withValue(name: ReservationEntryField, value: string | boolean): ReservationEntryDraft {
    return new ReservationEntryDraft({
      ...this.payload,
      fields: { ...this.payload.fields, [name]: { ...this.payload.fields[name], value, errors: [] } },
    });
  }

  get property(): EntryProperty | undefined {
    return this.payload.properties.find((item) => item.id === this.value('item'));
  }

  get dates(): ReservationDates {
    const start = this.value('check_in');
    const end = this.value('check_out');
    const nights = Math.max(0, Math.round((Date.parse(end) - Date.parse(start)) / 86400000)) || 0;
    return new ReservationDates(start, end, nights, `${start} - ${end}`, nights ? `${nights} night${nights === 1 ? '' : 's'}` : 'Choose valid dates');
  }

  dateLabel(name: 'check_in' | 'check_out'): string {
    const value = this.value(name);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return 'Not selected';
    const date = new Date(`${value}T12:00:00Z`);
    return Number.isNaN(date.getTime()) ? 'Not selected' : date.toLocaleDateString('en-US', {
      weekday: 'short', year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC',
    });
  }

  get hasErrors(): boolean {
    return this.payload.errors.length > 0 || Object.values(this.payload.fields).some((field) => field.errors.length > 0);
  }
}
