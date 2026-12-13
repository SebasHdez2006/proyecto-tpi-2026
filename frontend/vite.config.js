/**
 * Configuración de Vite para el frontend del carné institucional UES.
 *
 * - `base: '/'`: rutas absolutas desde la raíz (el PWA se sirve bajo el
 *   mismo origen que la API tras el proxy de nginx).
 * - `VitePWA`: genera el manifest del PWA y el service worker (sw.js) con
 *   workbox: precache del shell completo para que la app funcione offline
 *   (identidad sin internet es un requisito del proyecto).
 * - `server.port 5173`: puerto del dev server de Vite.
 */
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  base: '/',
  plugins: [
    react(),
    VitePWA({
      // autoUpdate: el SW se actualiza solo cuando hay una versión nueva del
      // build — el usuario siempre tiene la última PWA sin acción manual.
      registerType: 'autoUpdate',
      includeAssets: ['icons/icon-192.png', 'icons/icon-512.png'],
      manifest: {
        name: 'Carné Institucional — UES',
        short_name: 'Carné UES',
        description: 'Carné institucional UES: expediente, fotografía, citas y trámites',
        theme_color: '#AE152D',
        background_color: '#EDEDEF',
        display: 'standalone',
        start_url: '/',
        shortcuts: [
          { name: 'Mi carné', url: '/?vista=carne' },
          { name: 'Mis citas', url: '/?vista=citas' },
        ],
        icons: [
          { src: 'icons/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png' },
          {
            src: 'icons/icon-512-maskable.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'maskable',
          },
        ],
      },
      workbox: {
        // SPA fallback: cualquier ruta que no sea API sirve index.html para
        // que el router del lado cliente resuelva la vista (deep links).
        navigateFallback: '/index.html',
        // Las llamadas a /api/ NUNCA pasan por el fallback del SW: van a la red.
        navigateFallbackDenylist: [/^\/api\//],
        // Precache completo del shell + fuentes autoalojadas (identidad sin internet)
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2}'],
        runtimeCaching: [
          {
            // La configuración del nodo debe reflejar siempre el proceso que
            // respondió y puede incluir valores operativos que no deben
            // persistir en Cache Storage.
            urlPattern: ({ url }) => url.pathname === '/api/v1/entorno',
            handler: 'NetworkOnly',
          },
          {
            // API: NetworkFirst — intenta red primero (datos frescos), cae a
            // caché si está offline; 5 s de timeout de red, caché de 5 min
            // y máx 50 entradas para no inflar el storage.
            urlPattern: ({ url }) => url.pathname.startsWith('/api/'),
            handler: 'NetworkFirst',
            options: {
              cacheName: 'api-cache',
              networkTimeoutSeconds: 5,
              expiration: { maxEntries: 50, maxAgeSeconds: 300 },
            },
          },
          {
            // Fuvers: cache-first con versionado por nombre de archivo
            // (las fuentes no cambian de nombre entre builds, caché de 1 año).
            urlPattern: ({ url }) => url.pathname.startsWith('/fonts/'),
            handler: 'CacheFirst',
            options: {
              cacheName: 'fonts-cache',
              expiration: { maxEntries: 10, maxAgeSeconds: 60 * 60 * 24 * 365 },
            },
          },
        ],
      },
    }),
  ],
  server: { port: 5173 },
})
