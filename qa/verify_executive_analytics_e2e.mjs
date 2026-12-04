import { chromium } from 'playwright';
import fs from 'fs';

const creds = JSON.parse(fs.readFileSync('qa/.qa_credentials.json', 'utf8')).accounts;
const founder = Object.values(creds).find(a => a.email === 'qa.founder@example.com');
const emp = Object.values(creds).find(a => a.email === 'qa.employee.a@example.com');
const BASE = 'http://127.0.0.1:5173';

async function login(page, email, password) {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await page.fill('input[type="email"]', email);
  await page.fill('input[type="password"]', password);
  await page.click('button[type="submit"]');
  await page.waitForURL(u => !u.pathname.includes('/login'), { timeout: 15000 });
}

(async () => {
  const browser = await chromium.launch();

  // 1. Founder /dashboard + /analytics + branch switching
  const ctx1 = await browser.newContext({ viewport: { width: 1366, height: 768 } });
  const p1 = await ctx1.newPage();
  const errs = [];
  p1.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });

  await login(p1, founder.email, founder.password);
  await p1.goto(`${BASE}/dashboard`, { waitUntil: 'networkidle' });
  const sel = p1.locator('[data-testid="global-branch-selector"]');
  for (const label of ['Chennai Branch (CH)', 'Coimbatore Branch (CBE)', 'All Branches (Consolidated)']) {
    await sel.selectOption({ label });
    await p1.waitForTimeout(500);
  }
  await p1.screenshot({ path: 'qa/screenshots/exec_dashboard_founder.png', fullPage: true });
  await p1.goto(`${BASE}/analytics`, { waitUntil: 'networkidle' });

  // 2. Employee branch selector disabled check
  const ctx2 = await browser.newContext();
  const p2 = await ctx2.newPage();
  await login(p2, emp.email, emp.password);
  await p2.goto(`${BASE}/dashboard`, { waitUntil: 'networkidle' });
  const empDisabled = await p2.locator('[data-testid="global-branch-selector"]').isDisabled();
  console.log('Founder console errors:', errs.length, '| Employee selector disabled:', empDisabled);

  await browser.close();
  if (errs.length > 0 || !empDisabled) process.exit(1);
})();
