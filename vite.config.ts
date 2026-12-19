import {defineConfig} from 'vite';

// In development the browser talks to /api on the Vite origin and Vite forwards it to FastAPI.
export default defineConfig({
 server:{proxy:{'/api':{target:process.env.VITE_DEV_API_TARGET||'http://127.0.0.1:8000',changeOrigin:true}}}
});
