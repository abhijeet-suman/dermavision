/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        sage: {
          50: '#F3EDE5',
          100: '#ECE2D6',
          200: '#D8C5B5',
          300: '#C2A692',
          400: '#A9826D',
          500: '#30221E',
          600: '#46332D',
          700: '#30221E',
          800: '#261B18',
          900: '#1D1412',
        },
        tealcare: {
          50: '#F3EDE5',
          100: '#EAE0D4',
          200: '#D8C5B5',
          500: '#A9826D',
          600: '#65483D',
          700: '#30221E',
        },
        warm: {
          50: '#F3EDE5',
          100: '#ECE2D6',
          200: '#D8C5B5',
          300: '#C6AE9B',
        },
        charcoal: {
          900: '#30221E',
          800: '#43302A',
          700: '#65483D',
          600: '#7A5A4D',
          500: '#8D6E60',
          400: '#A9826D',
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
