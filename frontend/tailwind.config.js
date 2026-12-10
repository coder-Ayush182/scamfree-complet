/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        danger: {
          50: '#FCEBEB',
          100: '#F7C1C1',
          500: '#E24B4A',
          700: '#A32D2D',
          900: '#501313',
        },
        warn: {
          50: '#FAEEDA',
          500: '#BA7517',
          700: '#854F0B',
        },
        safe: {
          50: '#EAF3DE',
          500: '#639922',
          700: '#3B6D11',
        },
        brand: {
          50: '#FCEBEB',
          500: '#E24B4A',
          600: '#C93F3E',
          700: '#A32D2D',
        },
      },
      fontFamily: {
        sans: ['DM Sans', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-out',
        'slide-up': 'slideUp 0.3s ease-out',
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(12px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
    },
  },
  plugins: [],
}
