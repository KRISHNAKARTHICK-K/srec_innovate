/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      animation: {
        'status-pulse': 'statusPulse 2s ease-in-out infinite',
        'row-pulse': 'rowPulse 2.5s ease-in-out infinite',
        'glow': 'glow 2s ease-in-out infinite',
        'slide-in': 'slideIn 0.3s ease-out',
      },
      keyframes: {
        statusPulse: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.6' },
        },
        rowPulse: {
          '0%, 100%': { backgroundColor: 'transparent' },
          '50%': { backgroundColor: 'rgba(234, 179, 8, 0.04)' },
        },
        glow: {
          '0%, 100%': { boxShadow: '0 0 5px rgba(34,197,94,0.3)' },
          '50%': { boxShadow: '0 0 20px rgba(34,197,94,0.6)' },
        },
        slideIn: {
          '0%': { opacity: '0', transform: 'translateY(-10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
    },
  },
  plugins: [],
}
