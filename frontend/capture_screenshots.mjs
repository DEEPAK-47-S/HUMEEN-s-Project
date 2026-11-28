import { chromium } from 'playwright-core';
import fs from 'fs';
import path from 'path';

const BASE_URL = 'http://127.0.0.1:5173';
const SCREENSHOT_DIR = 'C:/deepak/coding/HUSEEM AI Company/frontend/screenshots';

if (!fs.existsSync(SCREENSHOT_DIR)) {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
}

const PAGES_TO_CAPTURE = [
  { path: '/login', name: '01_login_page' },
  { path: '/', name: '02_executive_dashboard' },
  { path: '/crm', name: '03_crm_pipeline' },
  { path: '/projects', name: '04_projects_workspaces' },
  { path: '/employees', name: '05_hrms_employees' },
  { path: '/attendance', name: '06_attendance_clock' },
  { path: '/leaves', name: '07_leave_management' },
  { path: '/founder', name: '08_founder_command_center' },
  { path: '/founder/workflows', name: '09_autonomous_workflows' },
];

async function capture() {
  console.log('--- STARTING PLAYWRIGHT REAL SCREENSHOT CAPTURE ---');
  const browser = await chromium.launch({ channel: 'msedge', headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  // 1. Capture Login
  console.log('Capturing /login...');
  await page.goto(`${BASE_URL}/login`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(3500); // Wait past 3s splash
  await page.screenshot({ path: `${SCREENSHOT_DIR}/01_login_page.png` });

  // 2. Perform Login
  await page.fill('input[type="email"]', 'founder@humeen.com');
  await page.fill('input[type="password"]', 'founder12345');
  await page.click('button[type="submit"]');
  await page.waitForTimeout(2000);

  // 3. Capture desktop pages
  for (const item of PAGES_TO_CAPTURE.slice(1)) {
    console.log(`Capturing ${item.path}...`);
    await page.goto(`${BASE_URL}${item.path}`, { waitUntil: 'networkidle', timeout: 15000 });
    await page.waitForTimeout(600);
    await page.screenshot({ path: `${SCREENSHOT_DIR}/${item.name}.png` });
  }

  // 4. Capture Mobile 390px
  console.log('Capturing Mobile 390px views...');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(500);
  await page.screenshot({ path: `${SCREENSHOT_DIR}/10_mobile_390_dashboard.png` });

  await page.goto(`${BASE_URL}/crm`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(500);
  await page.screenshot({ path: `${SCREENSHOT_DIR}/11_mobile_390_crm.png` });

  await browser.close();
  console.log(`\nALL SCREENSHOTS SAVED IN: ${SCREENSHOT_DIR}`);
}

capture().catch(err => {
  console.error('Capture error:', err);
  process.exit(1);
});
