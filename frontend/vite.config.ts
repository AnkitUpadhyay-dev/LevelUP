import os from 'node:os';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { VitePWA } from 'vite-plugin-pwa';

function getLocalLanIp(): string {
  const nets = os.networkInterfaces();
  for (const name of Object.keys(nets)) {
    for (const net of nets[name] || []) {
      if (net.family === 'IPv4' && !net.internal) {
        return net.address;
      }
    }
  }
  return '';
}

// https://vitejs.dev/config/
export default defineConfig(({ command }) => {
  const lanIp = command === 'serve' ? getLocalLanIp() : '';
  const devLanUrl = lanIp ? `http://${lanIp}:5173` : '';

  return {
    // Capacitor requires relative paths so the app works when loaded from the native webview
    base: './',
    define: {
      __DEV_LAN_URL__: JSON.stringify(devLanUrl),
    },
    plugins: [
      react(),
      VitePWA({
        registerType: 'autoUpdate',
        includeAssets: ['favicon.svg', 'pwa-192x192.svg', 'pwa-512x512.svg'],
        manifest: {
          name: 'LEVELUP — Real-Life Leveling System',
          short_name: 'LEVELUP',
          description: 'Transform your daily productivity, fitness, learning, and habits into an RPG progression system.',
          theme_color: '#070B14',
          background_color: '#070B14',
          display: 'standalone',
          orientation: 'portrait-primary',
          start_url: '/',
          icons: [
            {
              src: '/pwa-192x192.svg',
              sizes: '192x192',
              type: 'image/svg+xml',
              purpose: 'any maskable'
            },
            {
              src: '/pwa-512x512.svg',
              sizes: '512x512',
              type: 'image/svg+xml',
              purpose: 'any maskable'
            }
          ]
        },
        workbox: {
          globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2}']
        }
      })
    ],
    server: {
      host: true,
      port: 5173,
      proxy: {
        '/api': {
          target: process.env.VITE_PROXY_TARGET || 'https://levelup-dn8g.onrender.com',
          changeOrigin: true,
          secure: true,
        },
      },
    },
  };
});
