import { defineConfig, devices } from '@playwright/test';

const baseURL =
  process.env.QA_BASE_URL ||
  'https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app';

export default defineConfig({
  testDir: './qa/playwright/tests',
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  retries: 1,
  reporter: [
    ['list'],
    ['html', { outputFolder: 'qa/playwright/html-report', open: 'never' }],
    ['json', { outputFile: 'qa/playwright/results.json' }],
  ],
  use: {
    baseURL,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  projects: [
    {
      name: 'desktop-chromium',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } },
    },
    {
      name: 'mobile-chromium',
      use: { ...devices['Pixel 5'], viewport: { width: 390, height: 844 } },
    },
  ],
});
