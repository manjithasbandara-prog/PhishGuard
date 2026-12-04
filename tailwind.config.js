/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        midnight: "#021024",
        navy: "#052659",
        ocean: "#5483B3",
        sky: "#7DA0CA",
        ice: "#C1E8FF",
      },
    },
  },
  plugins: [],
};
