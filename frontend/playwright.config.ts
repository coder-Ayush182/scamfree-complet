import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests',
  use: { baseURL: 'http://localhost:18123', channel: 'msedge' },
  webServer: {
    command: 'python -c "import runpy; runpy.run_path(\'tests/browser_server.py\', run_name=\'__main__\')"',
    cwd: '../backend',
    url: 'http://127.0.0.1:18123/health',
    timeout: 90000,
  },
})
