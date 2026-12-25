// Notifications de Mirador.
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('push',e=>{let d={};try{d=e.data.json()}catch(x){}
  e.waitUntil(self.registration.showNotification(d.t||'Mirador',{body:d.b||'',icon:'/icone-192.png',badge:'/badge.png',tag:d.g||'mirador',renotify:true,data:{u:d.u||'/'}}))});
self.addEventListener('notificationclick',e=>{e.notification.close();e.waitUntil(self.clients.openWindow(e.notification.data.u))});
