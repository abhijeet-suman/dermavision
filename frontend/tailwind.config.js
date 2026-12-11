/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        sage: {
          50: '#F4F7F5',
          100: '#E5EDE8',
          200: '#CBDAD2',
          300: '#A6C0B3',
          400: '#7DA18F',
          500: '#5F8575',
          600: '#4A6B5D',
          700: '#3B564B',
          800: '#30453C',
          900: '#273831',
        },
        tealcare: {
          50: '#F0F7F7',
          100: '#DBECEE',
          200: '#B8DADF',
          500: '#3E7B82',
          600: '#316268',
          700: '#284F54',
        },
        warm: {
          50: '#FAF9F6',
          100: '#F4F2EC',
          200: '#EAE6DC',
        },
        charcoal: {
          900: '#1E2623',
          700: '#36413D',
          500: '#5A6762',
          400: '#798681',
        },
      },
      fontFamily: {
        sans: [
          'Inter',
          '-apple-system',
          'BlinkMacSystemFont',
          '"Segoe UI"',
          'Roboto',
          'sans-serif',
        ],
      },
      boxShadow: {
        card: '0 1px 3px rgba(30, 38, 35, 0.05), 0 1px 2px rgba(30, 38, 35, 0.04)',
        elevated: '0 4px 14px rgba(30, 38, 35, 0.07)',
      },
    },
  },
  plugins: [],
};
