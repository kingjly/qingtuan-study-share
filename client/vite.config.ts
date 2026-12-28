import {defineConfig} from 'vite'
import react from '@vitejs/plugin-react'
export default defineConfig({
 plugins: [react()],
 build:{target:['es2020','safari15']},
 server:{proxy:{'/api':'http://127.0.0.1:8765','/media':'http://127.0.0.1:8765'}}
})
