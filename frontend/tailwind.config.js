/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}",
    "./components/**/*.{js,jsx}",
    "./pages/**/*.{js,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: "#16152F",
        surface: "#242F49",
        "surface-2": "#343F59",
        border: "#384358",
        text: "#F1EEEA",
        muted: "#9AA3B8",
        faint: "#697388",
        accent: "#FFA586",
      },
      fontFamily: {
        serif: ["Fraunces", "serif"],
        sans: ["Inter", "sans-serif"],
      },
    },
  },
  plugins: [],
};
