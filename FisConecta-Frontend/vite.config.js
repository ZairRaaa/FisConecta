import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const target = env.DJANGO_PROXY_TARGET || 'http://127.0.0.1:8000';
  const proxy = Object.fromEntries(['/api', '/media'].map((path) => [path, { target, changeOrigin: true }]));

  return {
    esbuild: { jsx: 'automatic' },
    server: { proxy },
    preview: { proxy },
  };
});
