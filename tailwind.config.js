/** @type {import('tailwindcss').Config} */
// A.T. FIELD — Weather Defiance Index
// NativeWind token layer. Keep COLOR/FONT values in sync with theme.ts
// (theme.ts is canonical; this exposes the same tokens as utility classes).
module.exports = {
  content: ['./App.{js,jsx,ts,tsx}', './app/**/*.{js,jsx,ts,tsx}', './components/**/*.{js,jsx,ts,tsx}'],
  presets: [require('nativewind/preset')],
  theme: {
    extend: {
      colors: {
        // Surfaces
        void: '#000000',
        panel: '#0a0a0c',
        'panel-raised': '#121216',
        line: '#1c1c22',
        // Primary accents — NERV
        nerv: { DEFAULT: '#FF6600', hot: '#FF5500' },
        alert: '#FF0033',
        // Secondary accents
        stable: '#00FF66',
        warn: '#FAD02C',
        // Text
        'ink-primary': '#F2F2F4',
        'ink-muted': '#8A8A93',
      },
      fontFamily: {
        // Heavy condensed sans — wire to a loaded face in your Expo config.
        sans: ['Oswald_700Bold'],
        mono: ['SpaceMono'],
      },
      letterSpacing: {
        wider: '3px',
        widest: '4px',
      },
      borderRadius: {
        none: '0px',
        cut: '2px', // maximum allowed softness
      },
      borderWidth: {
        DEFAULT: '2px', // tactical default is 2px, not 1px
        hairline: '1px',
        heavy: '4px',
      },
      keyframes: {
        // Web/preview parity; on-device blink runs through Reanimated.
        blink: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.15' },
        },
        pulse: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.4' },
        },
      },
      animation: {
        blink: 'blink 700ms steps(1, end) infinite',
        pulse: 'pulse 1400ms ease-in-out infinite',
      },
    },
  },
  plugins: [],
};
