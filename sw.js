// Notifications de Mirador.
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('push',e=>{let d={};try{d=e.data.json()}catch(x){}
  // Les amis qui ont choisi l'anglais reçoivent l'annonce en anglais.
  const an=async()=>{try{const r=await caches.match('/langue');if(d.g==='video'&&r&&await r.text()==='en'){const n=(/(\d+) nouvelles/.exec(d.t)||[])[1];d.t=n?`🎬 ${n} new videos on Mirador!`:'🎬 New video on Mirador!';d.b='Who came past the camera? Come and guess!';d.u='/en/'}}catch(x){}};
  e.waitUntil(an().then(()=>self.registration.showNotification(d.t||'Mirador',{body:d.b||'',icon:'/icone-192.png',badge:'/badge.png',tag:d.g||'mirador',renotify:true,data:{u:d.u||'/'}})))});
self.addEventListener('notificationclick',e=>{e.notification.close();e.waitUntil(self.clients.openWindow(e.notification.data.u))});
