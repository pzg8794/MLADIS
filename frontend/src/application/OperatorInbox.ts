import { HttpClient } from '../infrastructure/HttpClient';

export type Inbox = {
  unread: number;
  items: {id: number; title: string; created: string; read: boolean; href: string}[];
};
export type Preferences = {
  manual: Record<'sms' | 'whatsapp', boolean>;
  inbox: boolean; sms: boolean; whatsapp: boolean; topics: string[];
  titles: Record<string,string>; reminder: number; quiet: boolean; start: string; end: string; zone: string; revision: number;
};
export type Team = {
  version:number; members:{id:number;name:string}[];
  policy:{groups:Record<string,number[]>; routes:Record<string,string>; templates:Record<string,string>;
    levels:{minutes:number;group:string}[]};
};
export type AlertSettings = Inbox & {
  drafts: {
    count: number;
    preview: Record<'sms' | 'whatsapp', string>;
    items: {id:number; channel:'sms'|'whatsapp'; topic:string; created:string; body:string}[];
  };
  preferences: Preferences;
  routing?:Team;
  contact?:{phone:string;email:string};
  analytics:{days:number;inbox:number;read:number;escalations:number;topics:{topic:string;count:number}[]};
  channels: {
    zones: string[]; key: string; devices: string[]; sms: boolean; whatsapp: boolean; serviceReplies:boolean;
    delivery: {channel: string; status: string; count: number}[];
  };
};

class OperatorInbox {
  private http = new HttpClient({baseUrl: ''});
  private path = '/api/ops/inbox/';
  private details = this.path + '?preferences=1';
  private scope = '/ops/notifications/';

  list() { return this.http.get<Inbox>(this.path); }
  read(id: number | 'all') { return this.http.post<Inbox>(this.path, {action:'read', id}); }
  settings(days=7) { return this.http.get<AlertSettings>(this.details+"&days="+days); }
  async update(action: string, fields: object = {}) {
    const result = await this.http.post<AlertSettings>(this.details, {action, ...fields});
    window.dispatchEvent(new Event('mladis:inbox'));
    return result;
  }

  supported() {
    return window.isSecureContext && 'Notification' in window && 'serviceWorker' in navigator && 'PushManager' in window;
  }
  async device() {
    if (!this.supported()) return '';
    const reg = await navigator.serviceWorker.getRegistration(this.scope);
    const subscription = await reg?.pushManager.getSubscription();
    if (!subscription) return '';
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(subscription.endpoint));
    return Array.from(new Uint8Array(digest), byte=>byte.toString(16).padStart(2,'0')).join('');
  }
  async connect(key: string) {
    if (await Notification.requestPermission() !== 'granted') throw new Error('Notifications are blocked in this browser.');
    const reg = await navigator.serviceWorker.register(this.scope+'push.js', {scope:this.scope});
    if (!reg.active) {
      const worker = reg.installing || reg.waiting;
      if (!worker) throw new Error('Unable to register push notifications.');
      await new Promise<void>((resolve, reject)=>{
        const timeout = setTimeout(()=>reject(new Error('Push activation timed out.')),10000);
        worker.addEventListener('statechange',()=>{
          if (worker.state === 'activated') {clearTimeout(timeout); resolve();}
        });
      });
    }
    const applicationServerKey = Uint8Array.from(atob(key.replace(/-/g,'+').replace(/_/g,'/')), c=>c.charCodeAt(0));
    const subscription = await reg.pushManager.getSubscription() ||
      await reg.pushManager.subscribe({userVisibleOnly:true, applicationServerKey});
    try {
      return await this.update('subscribe', {key, subscription:subscription.toJSON()});
    } catch (error) {
      if (error instanceof Error && error.message.includes('endpoint'))
        throw new Error(error.message+' Host: '+new URL(subscription.endpoint).hostname);
      throw error;
    }
  }
  async disconnect(device: string) {
    const result = await this.update('unsubscribe',{device});
    const reg = await navigator.serviceWorker.getRegistration(this.scope);
    const sub = await reg?.pushManager.getSubscription();
    await sub?.unsubscribe();
    return result;
  }
}

export const operatorInbox = new OperatorInbox();
