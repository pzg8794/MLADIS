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

  records(directory: string, search: string, status: string, page: number) {
    return this.repository.records(new URLSearchParams({directory,search,status,page:String(page)}));
  }

  async loadWorkspace(): Promise<SettingsWorkspace> {
    return this.repository.getWorkspace();
  }
}
