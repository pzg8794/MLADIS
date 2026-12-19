import { SettingsWorkspace } from '../domain/settings';
import { createWorkspaceMetadata } from '../domain/workspaceMetadata';
import type { OpsWorkspaceRepository } from './OpsWorkspaceRepository';

import type { BookingUpdate, FinanceUpdate, FinanceSummary, NotificationUpdate, ProfileUpdate } from '../domain/models';

export class SettingsRepository {
  async saveBranding(update: FormData): Promise<SettingsWorkspace> {
    return new SettingsWorkspace(await this.opsRepository.saveBranding(update));
  }

  finance(period: string): Promise<FinanceSummary> {
    return this.opsRepository.finance(period);
  }

  async saveProfile(update: ProfileUpdate | BookingUpdate | FinanceUpdate | NotificationUpdate): Promise<SettingsWorkspace> {
    return new SettingsWorkspace(await this.opsRepository.saveProfile(update));
  }

  constructor(private readonly opsRepository: OpsWorkspaceRepository) {}

  records(query: URLSearchParams) {
    return this.opsRepository.settingsRecords(query);
  }

  async getWorkspace(): Promise<SettingsWorkspace> {
    try {
      return new SettingsWorkspace(await this.opsRepository.getSettings(), createWorkspaceMetadata('api'));
    } catch {
      return new SettingsWorkspace(null, createWorkspaceMetadata('fallback', ['settings API snapshot']));
    }
  }
}
