import { defineConfig } from '@playwright/test';

const webServer = [
  { command: 'npm start', url: 'http://127.0.0.1:8080', reuseExistingServer: !process.env.CI },
];
if (process.env.ATLAS_STREAMLIT === '1') {
  webServer.push({
    command: 'python -m streamlit run app.py --server.headless true --server.address 127.0.0.1 --server.port 8501',
    url: 'http://127.0.0.1:8501/_stcore/health',
    env: { ATLAS_ACTUALIZAR: '0', STREAMLIT_BROWSER_GATHER_USAGE_STATS: 'false' },
    reuseExistingServer: !process.env.CI,
  });
}

export default defineConfig({
  testDir: './tests',
  testMatch: '**/*.spec.js',
  reporter: 'list',
  use: {
    baseURL: 'http://127.0.0.1:8080',
    viewport: { width: 1440, height: 900 },
    locale: 'es-MX',
    timezoneId: 'America/Mexico_City',
    launchOptions: { executablePath: process.env.CHROMIUM_PATH },
    screenshot: process.env.ATLAS_SCREENSHOTS ? 'on' : 'only-on-failure',
  },
  webServer,
});
