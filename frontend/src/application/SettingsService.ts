import type { SettingsWorkspace } from '../domain/settings';
import type { SettingsRepository } from '../infrastructure/SettingsRepository';

import type { BookingUpdate, FinanceUpdate, FinanceSummary, NotificationUpdate, ProfileUpdate } from '../domain/models';

export class SettingsService {
  async saveBranding(update: FormData): Promise<SettingsWorkspace> {
    return this.repository.saveBranding(update);
  }

  finance(period: string): Promise<FinanceSummary> {
    return this.repository.finance(period);
  }

  async saveProfile(update: ProfileUpdate | BookingUpdate | FinanceUpdate | NotificationUpdate): Promise<SettingsWorkspace> {
    return this.repository.saveProfile(update);
  }

  constructor(private readonly repository: SettingsRepository) {}

  async loadWorkspace(): Promise<SettingsWorkspace> {
    return this.repository.getWorkspace();
  }
}
