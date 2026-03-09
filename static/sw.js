const CACHE_NAME = 'precise-v2-cache';
const urlsToCache = [
    '/',
    '/index.html',
    '/auth.html',
    '/dashboard.html',
    '/profile.html',
    '/classroom.html',
    '/style.css?v=3',
    'https://unpkg.com/lucide@latest'
];

self.addEventListener('install', event => {
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then(cache => cache.addAll(urlsToCache))
    );
});

self.addEventListener('fetch', event => {
    // Try network first, then cache (NetworkFirst strategy for API and HTML)
    event.respondWith(
        fetch(event.request).catch(() => caches.match(event.request))
    );
});
