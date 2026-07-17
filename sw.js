/* ========================================================
 *  美味餽雅店 - Service Worker
 *  策略：
 *   1) App Shell（HTML / manifest / icons）→ Cache First，安裝時預先快取
 *   2) 同源其他請求               → Stale-While-Revalidate
 *   3) 跨網域請求（字型 / 圖片 / CDN）→ Network First，失敗才退回快取
 * ======================================================== */

const CACHE_VERSION   = 'v1.0.0';
const APP_SHELL_CACHE = `weiya-tastytea-shell-${CACHE_VERSION}`;
const RUNTIME_CACHE   = `weiya-tastytea-runtime-${CACHE_VERSION}`;

// 需要在安装阶段預先快取的核心檔案（App Shell）
const APP_SHELL_FILES = [
  './',
  './index.html',
  './manifest.json',
  './icons/icon-192.png',
  './icons/icon-512.png'
];

// ─────────────────────────────────────────────
//  安裝階段：預先快取 App Shell
// ─────────────────────────────────────────────
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(APP_SHELL_CACHE)
      .then((cache) => cache.addAll(APP_SHELL_FILES))
      .then(() => self.skipWaiting())
  );
});

// ─────────────────────────────────────────────
//  啟用階段：清除舊版本快取
// ─────────────────────────────────────────────
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames
          .filter((name) => name !== APP_SHELL_CACHE && name !== RUNTIME_CACHE)
          .map((name) => caches.delete(name))
      );
    }).then(() => self.clients.claim())
  );
});

// ─────────────────────────────────────────────
//  攔截請求
// ─────────────────────────────────────────────
self.addEventListener('fetch', (event) => {
  const { request } = event;

  // 只處理 GET 請求，避免快取到表單提交 (POST 至 Supabase 等)
  if (request.method !== 'GET') return;

  const requestUrl = new URL(request.url);
  const isSameOrigin = requestUrl.origin === self.location.origin;

  // 導覽請求（例如直接輸入網址 / 重新整理）→ Cache First，離線時退回快取的 index.html
  if (request.mode === 'navigate') {
    event.respondWith(
      fetch(request)
        .then((response) => {
          const clone = response.clone();
          caches.open(APP_SHELL_CACHE).then((cache) => cache.put('./index.html', clone));
          return response;
        })
        .catch(() => caches.match('./index.html'))
    );
    return;
  }

  if (isSameOrigin) {
    // 同源靜態資源 → Stale-While-Revalidate
    event.respondWith(
      caches.open(APP_SHELL_CACHE).then((cache) =>
        cache.match(request).then((cachedResponse) => {
          const fetchPromise = fetch(request)
            .then((networkResponse) => {
              cache.put(request, networkResponse.clone());
              return networkResponse;
            })
            .catch(() => cachedResponse);
          return cachedResponse || fetchPromise;
        })
      )
    );
  } else {
    // 跨網域資源（Unsplash 圖片、Google Fonts、Tailwind CDN、lucide 圖示）→ Network First
    event.respondWith(
      caches.open(RUNTIME_CACHE).then((cache) =>
        fetch(request)
          .then((networkResponse) => {
            if (networkResponse && networkResponse.status === 200) {
              cache.put(request, networkResponse.clone());
            }
            return networkResponse;
          })
          .catch(() => cache.match(request))
      )
    );
  }
});

// ─────────────────────────────────────────────
//  接收前端訊息（例如強制更新）
// ─────────────────────────────────────────────
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});
