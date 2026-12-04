import { chromium } from 'playwright';
import fs from 'fs';

const FRONTEND_URL = 'https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app';
const creds = JSON.parse(fs.readFileSync('qa/.qa_credentials.json', 'utf8'));
fs.mkdirSync('qa/screenshots', { recursive: true });

async function run() {
  const browser = await chromium.launch({ headless: true });
  const results = { task2_employees: [], task4_roles: [] };

  try {
    // 1. TASK 2: Login as Founder & create Employee A and Employee B via UI
    const founderCtx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await founderCtx.newPage();
    await page.goto(`${FRONTEND_URL}/login`, { waitUntil: 'networkidle' });
    await page.fill('input[type="email"], input[name="email"], input[placeholder*="email" i]', 'deepak@humeen.com');
    await page.fill('input[type="password"]', 'Admin@123');
    await page.click('button[type="submit"]');
    await page.waitForURL((url) => !url.pathname.includes('/login'), { timeout: 20000 });

    await page.goto(`${FRONTEND_URL}/employees`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(1500);

    for (const emp of [
      { firstName: 'Arun', lastName: 'Kumar', name: 'Arun Kumar', email: 'qa.employee.a@example.com', designation: 'Software Developer', branch: 'Coimbatore', dept: 'Engineering' },
      { firstName: 'Priya', lastName: 'Sharma', name: 'Priya Sharma', email: 'qa.employee.b@example.com', designation: 'HR Executive', branch: 'Coimbatore', dept: 'Human Resources' },
    ]) {
      // Check if already in table
      const bodyText = await page.textContent('body');
      if (bodyText && bodyText.includes(emp.name)) {
        results.task2_employees.push({ email: emp.email, name: emp.name, status: 'ALREADY_EXISTS_IN_TABLE' });
        continue;
      }
      const addBtn = page.locator('button:has-text("New Employee Master Registration")').first();
      await addBtn.click();
      await page.waitForTimeout(500);

      // Fill modal form fields
      const modal = page.locator('form').last();
      const firstInput = modal.locator('input[placeholder*="Deepak" i], input').nth(0);
      await firstInput.fill(emp.firstName);
      const lastInput = modal.locator('input').nth(1);
      await lastInput.fill(emp.lastName);

      const emailInput = modal.locator('input[type="email"]').first();
      if (await emailInput.count()) await emailInput.fill(emp.email);

      // Select branch & department if selects exist
      const selects = modal.locator('select');
      const sCount = await selects.count();
      for (let i = 0; i < sCount; i++) {
        const opts = await selects.nth(i).locator('option').allTextContents();
        const matchBranch = opts.find((o) => o.toLowerCase().includes('coimbatore') || o.toLowerCase().includes('cbe'));
        const matchDept = opts.find((o) => o.toLowerCase().includes(emp.dept.toLowerCase()));
        if (matchBranch) await selects.nth(i).selectOption({ label: matchBranch });
        else if (matchDept) await selects.nth(i).selectOption({ label: matchDept });
      }

      const submitBtn = modal.locator('button[type="submit"]').first();
      const [resp] = await Promise.all([
        page.waitForResponse((r) => r.url().includes('/employees') && r.request().method() === 'POST', { timeout: 15000 }).catch(() => null),
        submitBtn.click(),
      ]);
      await page.waitForTimeout(1500);
      await page.reload({ waitUntil: 'networkidle' });
      const afterText = await page.textContent('body');
      const persisted = Boolean(afterText && afterText.includes(emp.name));
      results.task2_employees.push({
        email: emp.email,
        name: emp.name,
        apiStatus: resp ? resp.status() : 'NO_POST_CAPTURED',
        persistedAfterReload: persisted,
      });
    }
    await page.screenshot({ path: 'qa/screenshots/task2_employees.png', fullPage: true });
    await founderCtx.close();

    // 2. TASK 4: Test all 13 QA role accounts in independent browser contexts
    for (const [key, acc] of Object.entries(creds.accounts)) {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const p = await ctx.newPage();
      await p.goto(`${FRONTEND_URL}/login`, { waitUntil: 'networkidle' });
      await p.fill('input[type="email"], input[name="email"], input[placeholder*="email" i]', acc.email);
      await p.fill('input[type="password"]', acc.password);
      await p.click('button[type="submit"]');
      try {
        await p.waitForURL((url) => !url.pathname.includes('/login'), { timeout: 15000 });
        const landedUrl = p.url();
        await p.reload({ waitUntil: 'networkidle' });
        const persistedUrl = p.url();
        results.task4_roles.push({
          key,
          role: acc.role,
          email: acc.email,
          loginOk: true,
          landedUrl,
          persistedAfterRefresh: !persistedUrl.includes('/login'),
        });
      } catch (e) {
        results.task4_roles.push({
          key,
          role: acc.role,
          email: acc.email,
          loginOk: false,
          error: 'Login redirect timeout',
        });
      }
      await ctx.close();
    }
  } finally {
    await browser.close();
  }

  console.log(JSON.stringify(results, null, 2));
}

run().catch((e) => {
  console.error(e);
  process.exit(1);
});
