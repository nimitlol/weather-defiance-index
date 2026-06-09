/** @type {import('tailwindcss').Config} */
// A.T. Field web dashboard. The component uses Tailwind arbitrary values for
// the NERV palette so it's portable, but the named tokens are mirrored here
// (and in ../theme.ts) for convenience if you build more screens.
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        void: "#000000",
        panel: "#0A0A0C",
        nerv: { DEFAULT: "#FF6600", hot: "#FF5500" },
        alert: "#FF0033",
        stable: "#00FF66",
        warn: "#FAD02C",
      },
      fontFamily: {
        sans: ["ui-sans-serif", "system-ui", "Oswald", "Arial Narrow", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};
