self.addEventListener("install", event=>event.waitUntil(self.skipWaiting()));
self.addEventListener("push", event => {
  const data = event.data.json();
  event.waitUntil(self.registration.showNotification("MLADIS", {
    body: data.title, data: {path: data.path}
  }).then(async () => {
    if (!data.receipt) return;
    const path = "/api/ops/inbox/?receipt=1";
    const response = await fetch(path, {cache:"no-store"});
    if (!response.ok) return;
    const {csrf} = await response.json();
    await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-CSRFToken":csrf},
      body:JSON.stringify({action:"displayed",receipt:data.receipt})});
  }));
});
self.addEventListener("notificationclick", event => {
  event.notification.close();
  const path = event.notification.data.path;
  event.waitUntil(clients.openWindow(/^\/ops\/[a-z]+\/$/.test(path) ? path : "/ops/settings/"));
});
