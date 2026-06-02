/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: {
          base: "#0B0E11",
          surface: "#12161B",
          surface2: "#1A1F26",
          surface3: "#222932",
        },
        border: {
          subtle: "#1F262E",
          default: "#2A323C",
          strong: "#3A434F",
          focus: "#4F8CFF",
        },
        text: {
          primary: "#E6EAF0",
          secondary: "#9AA4B2",
          muted: "#6B7280",
          inverse: "#0B0E11",
        },
        accent: {
          DEFAULT: "#4F8CFF",
          hover: "#6BA0FF",
          pressed: "#3C73DB",
        },
        status: {
          success: "#34D399",
          warn: "#F59E0B",
          danger: "#EF4444",
          info: "#60A5FA",
          neutral: "#6B7280",
        },
        data: {
          real: "#60A5FA",
          synthetic: "#A78BFA",
          rejected: "#6B7280",
          uplift: "#34D399",
        }
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      borderRadius: {
        sm: "2px",
        md: "4px",
        lg: "6px",
      },
      fontSize: {
        display: ["28px", { lineHeight: "34px", letterSpacing: "-0.01em", fontWeight: "600" }],
        h1: ["22px", { lineHeight: "28px", fontWeight: "600" }],
        h2: ["18px", { lineHeight: "24px", fontWeight: "600" }],
        h3: ["15px", { lineHeight: "20px", fontWeight: "600" }],
        body: ["14px", { lineHeight: "20px" }],
        bodySm: ["13px", { lineHeight: "18px" }],
        caption: ["12px", { lineHeight: "16px", fontWeight: "500" }],
        mono: ["13px", { lineHeight: "18px" }],
      }
    },
  },
  plugins: [],
}
