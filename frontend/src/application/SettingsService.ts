import type { SettingsWorkspace } from '../domain/settings';
import type { SettingsRepository } from '../infrastructure/SettingsRepository';

import type { BookingUpdate, ProfileUpdate } from '../domain/models';

export class SettingsService {
  async saveBranding(update: FormData): Promise<SettingsWorkspace> {
    return this.repository.saveBranding(update);
  }

  async saveProfile(update: ProfileUpdate | BookingUpdate): Promise<SettingsWorkspace> {
    return this.repository.saveProfile(update);
  }

  constructor(private readonly repository: SettingsRepository) {}

  async loadWorkspace(): Promise<SettingsWorkspace> {
    return this.repository.getWorkspace();
  }
}
