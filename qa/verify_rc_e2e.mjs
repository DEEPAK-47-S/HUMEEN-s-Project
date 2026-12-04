import { chromium } from 'playwright';
import fs from 'fs';

const creds = JSON.parse(fs.readFileSync('qa/.qa_credentials.json', 'utf8')).accounts;
const admin = Object.values(creds).find(a => a.email === 'qa.admin@example.com');
const founder = Object.values(creds).find(a => a.email === 'qa.founder@example.com');
const BASE = 'http://127.0.0.1:5173';

async function login(page, email, password) {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await page.fill('input[type="email"]', email);
  await page.fill('input[type="password"]', password);
  await page.click('button[type="submit"]');
  await page.waitForURL(url => !url.pathname.includes('/login'), { timeout: 15000 });
}

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext();
  const page = await context.newPage();
  const errors = [];
  page.on('console', msg => { if (msg.type() === 'error') { console.log('CONSOLE_ERR:', msg.text()); errors.push(msg.text()); } });
  page.on('response', r => { if (r.status() >= 400) console.log('HTTP_ERR:', r.status(), r.url()); });

  // 1. Super Admin Data Feeding UI
  await login(page, admin.email, admin.password);
  await page.goto(`${BASE}/settings`, { waitUntil: 'networkidle' });
  const hasHeading = await page.locator('text=Super Admin Data Feed').isVisible();
  await page.click('button:has-text("Preview Dataset")');
  await page.waitForTimeout(1500);
  console.log('DataFeeding UI visible:', hasHeading);

  // 2. Founder Branch Switching
  const ctx2 = await browser.newContext();
  const page2 = await ctx2.newPage();
  page2.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()); });
  await login(page2, founder.email, founder.password);
  await page2.goto(`${BASE}/dashboard`, { waitUntil: 'networkidle' });
  const select = page2.locator('select').first();
  if (await select.isVisible()) {
    const opts = await select.locator('option').allTextContents();
    console.log('Founder branch selector options:', opts);
  }
  console.log('Total console errors:', errors.length);
  await browser.close();
  if (!hasHeading || errors.length > 0) process.exit(1);
})();
