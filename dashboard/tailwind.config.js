/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Soft Charcoal · Dirty White — values mirror tokens.css (kept literal so
        // Tailwind alpha modifiers like bg-brass/10 compile)
        paper: "oklch(21% 0.005 85 / <alpha-value>)",
        paper2: "oklch(25% 0.005 85 / <alpha-value>)",
        paper3: "oklch(29.5% 0.006 85 / <alpha-value>)",
        ink: "oklch(92% 0.012 85 / <alpha-value>)",
        ink2: "oklch(81% 0.009 85 / <alpha-value>)",
        muted: "oklch(64% 0.007 85 / <alpha-value>)",
        brass: "oklch(90% 0.014 85 / <alpha-value>)",
        brassink: "oklch(20% 0.005 85 / <alpha-value>)",
        coral: "oklch(76% 0.011 85 / <alpha-value>)",
        ok: "oklch(75% 0.10 150 / <alpha-value>)",
        warn: "oklch(78% 0.12 75 / <alpha-value>)",
        danger: "oklch(66% 0.15 25 / <alpha-value>)",
        // legacy aliases so untouched files degrade gracefully
        background: "oklch(21% 0.005 85 / <alpha-value>)",
        surface: "oklch(25% 0.005 85 / <alpha-value>)",
        primary: "oklch(90% 0.014 85 / <alpha-value>)",
        accent: "oklch(76% 0.011 85 / <alpha-value>)",
      },
      fontFamily: {
        display: "var(--font-display)",
        body: "var(--font-body)",
        sans: "var(--font-body)",
        serif: "var(--font-display)",
        mono: "var(--font-mono)",
      },
      borderColor: {
        rule: "var(--color-rule)",
        rule2: "var(--color-rule-2)",
      },
      borderRadius: {
        card: "var(--radius-card)",
        input: "var(--radius-input)",
      },
      fontSize: {
        micro: ["10.5px", { letterSpacing: "0.10em" }],
      },
      transitionTimingFunction: {
        out: "var(--ease-out)",
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade': 'fadeIn 0.4s var(--ease-out)',
        // mobile shell: the nav drawer flies in from the edge, sheets rise
        'slide-in-left': 'slideInLeft 0.24s var(--ease-out)',
        'sheet-up': 'sheetUp 0.26s var(--ease-out)',
      },
      keyframes: {
        fadeIn: {
          from: { opacity: '0' },
          to: { opacity: '1' },
        },
        slideInLeft: {
          from: { transform: 'translateX(-100%)' },
          to: { transform: 'translateX(0)' },
        },
        sheetUp: {
          from: { transform: 'translateY(12px)', opacity: '0' },
          to: { transform: 'translateY(0)', opacity: '1' },
        },
      },
    },
  },
  plugins: [],
}
