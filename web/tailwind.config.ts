import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        v9: {
          bg: "#070b14",
          panel: "#0f172a",
          border: "#1e293b",
          cyan: "#00e5ff",
          amber: "#f59e0b",
          rose: "#f43f5e",
          emerald: "#10b981",
        },
      },
    },
  },
  plugins: [],
};
export default config;
