import { chromium } from 'playwright';
import fs from 'fs';

const creds = JSON.parse(fs.readFileSync('qa/.qa_credentials.json', 'utf8')).accounts;
const founder = Object.values(creds).find(a => a.email === 'qa.founder@example.com');
const BASE = 'http://127.0.0.1:5173';

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1366, height: 768 } });
  const errs = [];
  page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });

  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await page.fill('input[type="email"]', founder.email);
  await page.fill('input[type="password"]', founder.password);
  await page.click('button[type="submit"]');
  await page.waitForURL(u => !u.pathname.includes('/login'), { timeout: 15000 });

  await page.goto(`${BASE}/dashboard`, { waitUntil: 'networkidle' });
  const toggle = page.locator('[data-testid="theme-toggle"]');
  await toggle.click();
  await page.waitForTimeout(300);
  const isDark = await page.evaluate(() => document.documentElement.classList.contains('dark'));
  await page.screenshot({ path: 'qa/screenshots/dashboard_dark_mode.png', fullPage: true });
  console.log('Dark mode active:', isDark, '| console errors:', errs.length);
  await browser.close();
  if (!isDark || errs.length > 0) process.exit(1);
})();
