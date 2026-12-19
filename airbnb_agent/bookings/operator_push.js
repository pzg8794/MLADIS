self.addEventListener("push", event => {
  const data = event.data.json();
  event.waitUntil(self.registration.showNotification("MLADIS", {
    body: data.title, data: {path: data.path}
  }));
});
self.addEventListener("notificationclick", event => {
  event.notification.close();
  const path = event.notification.data.path;
  event.waitUntil(clients.openWindow(/^\/ops\/[a-z]+\/$/.test(path) ? path : "/ops/settings/"));
});
