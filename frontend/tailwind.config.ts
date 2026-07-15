import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./features/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        ink: "#17211b",
        leaf: "#0f6f40",
        lime: "#dff46a",
        mist: "#f4f7f1",
        clay: "#f97316",
      },
      boxShadow: {
        soft: "0 18px 50px rgba(25, 55, 38, .10)",
        card: "0 10px 30px rgba(25, 55, 38, .07)",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "Arial", "sans-serif"],
        display: ["var(--font-display)", "Georgia", "serif"],
      },
    },
  },
  plugins: [],
};

export default config;
