import tailwind from "@tailwindcss/vite";
export default {
  plugins: [tailwind()],
  build: {
    rollupOptions: {
      output: {
        manualChunks: { charts: ["recharts"], motion: ["framer-motion"] },
      },
    },
  },
};
