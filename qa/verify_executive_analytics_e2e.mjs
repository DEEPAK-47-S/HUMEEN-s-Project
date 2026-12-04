import { chromium } from 'playwright';
import fs from 'fs';

const creds = JSON.parse(fs.readFileSync('qa/.qa_credentials.json', 'utf8')).accounts;
const byEmail = Object.fromEntries(Object.values(creds).map(a => [a.email, a.password]));
const BASE = 'http://127.0.0.1:5173';

async function login(page, email) {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await page.fill('input[type="email"]', email);
  await page.fill('input[type="password"]', byEmail[email]);
  await page.click('button[type="submit"]');
  await page.waitForURL(u => !u.pathname.includes('/login'), { timeout: 15000 });
}

(async () => {
  const browser = await chromium.launch();
  const roles = [
    { email: 'qa.founder@example.com', expectEnabled: true, switchScopes: true },
    { email: 'qa.admin@example.com', expectEnabled: true, switchScopes: false },
    { email: 'qa.branchmanager@example.com', expectEnabled: false, switchScopes: false },
    { email: 'qa.employee.a@example.com', expectEnabled: false, switchScopes: false },
  ];

  for (const r of roles) {
    const ctx = await browser.newContext({ viewport: { width: 1366, height: 768 } });
    const page = await ctx.newPage();
    const errs = [];
    page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });

    await login(page, r.email);
    await page.goto(`${BASE}/dashboard`, { waitUntil: 'networkidle' });
    const sel = page.locator('[data-testid="global-branch-selector"]');
    const isDisabled = await sel.isDisabled();
    if (r.expectEnabled && isDisabled) throw new Error(`${r.email} selector unexpectedly disabled`);
    if (!r.expectEnabled && !isDisabled) throw new Error(`${r.email} selector unexpectedly enabled`);

    if (r.switchScopes) {
      for (const label of ['Chennai Branch (CH)', 'Coimbatore Branch (CBE)', 'All Branches (Consolidated)']) {
        await sel.selectOption({ label });
        await page.waitForTimeout(400);
      }
      await page.screenshot({ path: 'qa/screenshots/exec_dashboard_founder.png', fullPage: true });
    }
    await page.goto(`${BASE}/analytics`, { waitUntil: 'networkidle' });
    if (errs.length > 0) throw new Error(`${r.email} console errors: ${errs.join('; ')}`);
    console.log(`PASS role=${r.email} | selector_enabled=${!isDisabled} | console_errors=0`);
    await ctx.close();
  }

  await browser.close();
})();
