/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        nexus: {
          bg: '#080e1a',
          surface: '#0f172a',
          panel: '#131f35',
          elevated: '#1b2a44',
          border: '#253553',
          text: '#e2e8f0',
          muted: '#94a3b8',
          accent: '#38bdf8',
          'accent-strong': '#0ea5e9',
          ok: '#34d399',
          warn: '#fbbf24',
          danger: '#f87171',
        },
      },
      fontFamily: {
        sans: ['"Segoe UI"', 'Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"Cascadia Code"', '"JetBrains Mono"', 'Consolas', 'monospace'],
      },
    },
  },
  plugins: [],
};
