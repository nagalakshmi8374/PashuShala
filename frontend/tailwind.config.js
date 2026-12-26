/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        forest: {
          DEFAULT: '#14532D',
          dark: '#0f3f22',
          light: '#166534',
        },
        agri: {
          DEFAULT: '#16A34A',
          medium: '#15803D',
          soft: '#dcfce7',
        },
        cream: '#FFFDF5',
        earth: '#8B5E3C',
        harvest: '#F4B942',
        canvas: '#F8FAF7',
        ink: '#17251C',
        muted: '#64748B',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        card: '0 2px 10px -2px rgba(20, 83, 45, 0.08), 0 1px 3px rgba(20, 83, 45, 0.05)',
        soft: '0 10px 30px -10px rgba(20, 83, 45, 0.14)',
      },
    },
  },
  plugins: [],
}
