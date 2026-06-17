var CACHE = 'h3blog-v1';
var OFFLINE_URLS = ['/', '/cstatics/css/baidu-pan.css'];

self.addEventListener('install', function (e) {
    e.waitUntil(caches.open(CACHE).then(function (cache) {
        return cache.addAll(OFFLINE_URLS).catch(function () {});
    }));
    self.skipWaiting();
});

self.addEventListener('fetch', function (e) {
    if (e.request.method !== 'GET') return;
    e.respondWith(
        fetch(e.request).then(function (res) {
            var copy = res.clone();
            caches.open(CACHE).then(function (cache) { cache.put(e.request, copy); });
            return res;
        }).catch(function () {
            return caches.match(e.request);
        })
    );
});
