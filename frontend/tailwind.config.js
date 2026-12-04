/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: "#2563EB", // Primary Blue
          hover: "#1D4ED8",
          light: "#EFF6FF",
          dark: "#1E40AF"
        },
        navy: {
          DEFAULT: "#0F172A",
          dark: "#0B0F19"
        },
        surface: {
          DEFAULT: "#FFFFFF",
          secondary: "#F8FAFC",
          tertiary: "#F1F5F9"
        },
        border: "#E2E8F0",
        text: {
          main: "#1E293B",
          muted: "#64748B",
          subtle: "#94A3B8"
        }
      }
    },
  },
  plugins: [],
}
