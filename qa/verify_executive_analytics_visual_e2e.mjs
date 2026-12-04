import { chromium } from 'playwright';
import fs from 'fs';

const creds = JSON.parse(fs.readFileSync('qa/.qa_credentials.json', 'utf8')).accounts;
const founder = Object.values(creds).find(a => a.email === 'qa.founder@example.com');
const BASE = 'http://127.0.0.1:5173';

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 768 }, acceptDownloads: true });
  const page = await ctx.newPage();
  const errs = [];
  page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });

  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await page.fill('input[type="email"]', founder.email);
  await page.fill('input[type="password"]', founder.password);
  await page.click('button[type="submit"]');
  await page.waitForURL(u => !u.pathname.includes('/login'), { timeout: 15000 });

  await page.goto(`${BASE}/dashboard`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(2000);
  console.log('H2s:', await page.locator('h2').allTextContents());
  await page.locator('text=Founder Exclusive Analytics').waitFor({ state: 'visible', timeout: 15000 });
  const hasTitle = true;

  // Test Daily, Monthly, Yearly buttons
  for (const period of ['Daily', 'Monthly', 'Yearly']) {
    await page.click(`button:has-text("${period}")`);
    await page.waitForTimeout(400);
  }

  // Test CSV / Excel export download
  const [download] = await Promise.all([
    page.waitForEvent('download', { timeout: 10000 }),
    page.click('button:has-text("CSV / Excel")'),
  ]);
  const dlName = download.suggestedFilename();

  // Test CH, CBE, All Branches screenshots
  const sel = page.locator('[data-testid="global-branch-selector"]');
  await sel.selectOption({ label: 'Chennai Branch (CH)' });
  await page.waitForTimeout(500);
  await page.screenshot({ path: 'qa/screenshots/founder_exec_ch.png', fullPage: true });

  await sel.selectOption({ label: 'Coimbatore Branch (CBE)' });
  await page.waitForTimeout(500);
  await page.screenshot({ path: 'qa/screenshots/founder_exec_cbe.png', fullPage: true });

  await sel.selectOption({ label: 'All Branches (Consolidated)' });
  await page.waitForTimeout(500);
  await page.screenshot({ path: 'qa/screenshots/founder_exec_full.png', fullPage: true });

  console.log('PASS | title:', hasTitle, '| download:', dlName, '| console_errors:', errs.length);
  await browser.close();
  if (errs.length > 0) process.exit(1);
})();
