import { chromium } from 'playwright';
import fs from 'fs';

const creds = JSON.parse(fs.readFileSync('qa/.qa_credentials.json', 'utf8')).accounts;
const founder = Object.values(creds).find(a => a.email === 'qa.founder@example.com');
const BASE = 'http://127.0.0.1:5173';

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errs = [];
  page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });

  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await page.fill('input[type="email"]', founder.email);
  await page.fill('input[type="password"]', founder.password);
  await page.click('button[type="submit"]');
  await page.waitForURL(u => !u.pathname.includes('/login'), { timeout: 15000 });

  const select = page.locator('[data-testid="global-branch-selector"]');
  const scopes = ['Chennai Branch (CH)', 'Coimbatore Branch (CBE)', 'All Branches (Consolidated)'];
  const routes = ['/dashboard', '/employees', '/crm', '/finance', '/projects', '/support'];

  for (const label of scopes) {
    await page.goto(`${BASE}/dashboard`, { waitUntil: 'networkidle' });
    await page.waitForFunction(() => {
      const sel = document.querySelector('header select');
      return sel && sel.options.length >= 3;
    }, { timeout: 10000 });
    await select.selectOption({ label });
    await page.waitForTimeout(400);
    for (const route of routes) {
      await page.goto(`${BASE}${route}`, { waitUntil: 'networkidle' });
    }
    console.log(`PASS scope: ${label} across ${routes.length} routes`);
  }

  console.log('Total console errors:', errs.length);
  await browser.close();
  if (errs.length > 0) process.exit(1);
})();
