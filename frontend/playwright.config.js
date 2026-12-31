import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig, devices } from '@playwright/test'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const python = process.env.SAMANTA_PYTHON || 'python'
const apiBaseURL = 'http://127.0.0.1:8000'
const webBaseURL = 'http://127.0.0.1:5173'

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: webBaseURL,
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: {
        ...devices['Desktop Chrome'],
        channel: process.env.PW_CHANNEL || undefined,
      },
    },
  ],
  webServer: [
    {
      command: `${python} -m uvicorn app.main:app --host 127.0.0.1 --port 8000`,
      cwd: path.resolve(__dirname, '../backend'),
      url: `${apiBaseURL}/api/health`,
      reuseExistingServer: !process.env.CI,
      timeout: 120000,
      env: {
        AI_PROVIDER: 'deterministic',
        DATABASE_URL: 'sqlite:///./e2e_samanta.db',
        RATE_LIMIT_ENABLED: 'false',
        LANGSMITH_TRACING: 'false',
        GROQ_API_KEY: '',
        LLM_API_KEY: '',
        CORS_ORIGINS: `${webBaseURL},http://localhost:5173`,
        LOG_LEVEL: 'WARNING',
      },
    },
    {
      command: 'npm run dev -- --host 127.0.0.1 --port 5173 --strictPort',
      cwd: __dirname,
      url: webBaseURL,
      reuseExistingServer: !process.env.CI,
      timeout: 120000,
      env: {
        VITE_API_BASE_URL: apiBaseURL,
      },
    },
  ],
})
