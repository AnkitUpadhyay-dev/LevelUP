/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        hunter: {
          void: '#070B14',
          bg: '#0B0F19',
          surface: '#111827',
          card: '#161F33',
          border: '#1F293D',
          hover: '#1E293B',
          cyan: '#00F0FF',
          purple: '#A855F7',
          gold: '#F59E0B',
          emerald: '#10B981',
          crimson: '#EF4444',
          blue: '#3B82F6',
          muted: '#64748B',
          text: '#F1F5F9',
        }
      },
      boxShadow: {
        'glow-cyan': '0 0 20px rgba(0, 240, 255, 0.35)',
        'glow-purple': '0 0 20px rgba(168, 85, 247, 0.35)',
        'glow-gold': '0 0 20px rgba(245, 158, 11, 0.35)',
        'glow-crimson': '0 0 20px rgba(239, 68, 68, 0.35)',
      },
      keyframes: {
        glitch: {
          '0%, 100%': { transform: 'translate(0)' },
          '20%': { transform: 'translate(-2px, 2px)' },
          '40%': { transform: 'translate(-2px, -2px)' },
          '60%': { transform: 'translate(2px, 2px)' },
          '80%': { transform: 'translate(2px, -2px)' },
        },
        pulseGlow: {
          '0%, 100%': { opacity: 0.7, transform: 'scale(1)' },
          '50%': { opacity: 1, transform: 'scale(1.03)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        }
      },
      animation: {
        glitch: 'glitch 0.3s cubic-bezier(0.25, 0.46, 0.45, 0.94) both',
        'pulse-glow': 'pulseGlow 2.5s infinite ease-in-out',
        shimmer: 'shimmer 2.5s infinite linear',
      }
    },
  },
  plugins: [],
}
