import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      // Una entrada por página: inicio y página de venta del curso
      input: ['index.html', 'curso-ia.html'],
    },
  },
})
