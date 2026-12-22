import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: "#0a0a0b",
        panel: "#141416",
        panel2: "#1a1a1d",
        line: "#2a2a2f",
        red: "#d90429",
        red2: "#ef233c",
        steel: "#8d99ae",
        good: "#2ecc71",
        warn: "#f4b400",
      },
      fontFamily: {
        display: ["var(--font-display)", "ui-sans-serif", "system-ui"],
        body: ["var(--font-body)", "ui-sans-serif", "system-ui"],
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(217,4,41,0.4), 0 10px 30px rgba(0,0,0,0.4)",
      },
    },
  },
  plugins: [],
};
export default config;
