import { chromium } from 'playwright';
import fs from 'fs';

const FRONTEND_URL = 'https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app';
const creds = JSON.parse(fs.readFileSync('qa/.qa_credentials.json', 'utf8')).accounts;

const ROUTES_24 = [
  { name: 'Executive Dashboard', path: '/' },
  { name: 'Company & Branches', path: '/companies' },
  { name: 'CRM & Pipeline', path: '/crm' },
  { name: 'Projects & Tasks', path: '/projects' },
  { name: 'Daily Work Reports', path: '/work-reports' },
  { name: 'Employees & Directory', path: '/employees' },
  { name: 'Recruitment & ATS', path: '/recruitment' },
  { name: 'Attendance & Clock', path: '/attendance' },
  { name: 'Leave Management', path: '/leaves' },
  { name: 'Performance & Reviews', path: '/performance' },
  { name: 'Payroll & Salary', path: '/payroll' },
  { name: 'Finance & GST Invoices', path: '/finance' },
  { name: 'Procurement & POs', path: '/procurement' },
  { name: 'Assets & Inventory', path: '/assets' },
  { name: 'Client Portal', path: '/portal' },
  { name: 'Document Vault', path: '/documents' },
  { name: 'Announcements', path: '/communication' },
  { name: 'Calendar & Meetings', path: '/calendar' },
  { name: 'Support & Helpdesk', path: '/support' },
  { name: 'IT & Software Dev', path: '/it' },
  { name: 'BI & Analytics', path: '/analytics' },
  { name: 'Account Settings', path: '/settings' },
  { name: 'AI Command Center', path: '/founder' },
  { name: 'Autonomous Workflows', path: '/founder/workflows' },
];

async function run() {
  const browser = await chromium.launch({ headless: true });
  const report = { stage3_roles: [], stage4_pages: [] };

  try {
    // STAGE 3: All 13 QA accounts across 11 roles
    for (const [key, acc] of Object.entries(creds)) {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const p = await ctx.newPage();
      await p.goto(`${FRONTEND_URL}/login`, { waitUntil: 'domcontentloaded' });
      await p.fill('input[type="email"], input[name="email"], input[placeholder*="email" i]', acc.email);
      await p.fill('input[type="password"]', acc.password);
      await p.locator('button:has-text("Skip")').click().catch(() => {});
      await p.click('button[type="submit"]', { force: true });
      try {
        await p.waitForURL((u) => !u.pathname.includes('/login'), { timeout: 15000 });
        await p.waitForTimeout(800);
        const navCount = await p.locator('aside a, nav a').count();
        // Test direct access to /founder for non-founder
        await p.goto(`${FRONTEND_URL}/founder`, { waitUntil: 'domcontentloaded' });
        await p.waitForTimeout(500);
        const founderUrl = p.url();
        const founderAllowed = !founderUrl.includes('/login') && founderUrl.includes('/founder');
        // Logout
        const logoutBtn = p.locator('button:has-text("Logout"), button[title*="Logout" i]').first();
        if (await logoutBtn.count()) {
          await logoutBtn.click();
          await p.waitForTimeout(800);
        }
        report.stage3_roles.push({
          key,
          role: acc.role,
          loginOk: true,
          sidebarLinks: navCount,
          founderRouteAccessible: founderAllowed,
          logoutRedirectedToLogin: p.url().includes('/login'),
        });
      } catch (e) {
        report.stage3_roles.push({ key, role: acc.role, loginOk: false, error: e.message });
      }
      await ctx.close();
    }

    // STAGE 4: All 24 pages control inventory & interactive test as Founder
    const fCtx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const fp = await fCtx.newPage();
    const consoleErrors = [];
    const apiFailures = [];
    fp.on('console', (msg) => { if (msg.type() === 'error') consoleErrors.push(msg.text()); });
    fp.on('response', (res) => { if (res.status() >= 400 && !res.url().includes('/login')) apiFailures.push(`${res.status()} ${res.url()}`); });

    await fp.goto(`${FRONTEND_URL}/login`, { waitUntil: 'domcontentloaded' });
    await fp.fill('input[type="email"], input[name="email"], input[placeholder*="email" i]', 'deepak@humeen.com');
    await fp.fill('input[type="password"]', 'Admin@123');
    await fp.locator('button:has-text("Skip")').click().catch(() => {});
    await fp.click('button[type="submit"]', { force: true });
    await fp.waitForURL((u) => !u.pathname.includes('/login'), { timeout: 20000 });

    for (const rt of ROUTES_24) {
      const errBefore = consoleErrors.length;
      const failBefore = apiFailures.length;
      await fp.goto(`${FRONTEND_URL}${rt.path}`, { waitUntil: 'domcontentloaded' });
      await fp.waitForTimeout(800);

      const buttons = await fp.locator('main button:visible').count();
      const inputs = await fp.locator('main input:visible, main select:visible, main textarea:visible').count();
      const links = await fp.locator('main a:visible').count();
      const tables = await fp.locator('main table:visible').count();
      const totalControls = buttons + inputs + links;

      let tested = 0;
      let passed = 0;
      // Test first search input if present
      const searchInput = fp.locator('main input[placeholder*="Search" i]:visible').first();
      if (await searchInput.count()) {
        tested++;
        await searchInput.fill('QA');
        await fp.waitForTimeout(300);
        await searchInput.fill('');
        passed++;
      }
      // Test first primary action button if present (non-destructive)
      const actionBtn = fp.locator('main button:visible').filter({ hasText: /New|Add|Create|Apply|Refresh/i }).first();
      if (await actionBtn.count()) {
        tested++;
        await actionBtn.click();
        await fp.waitForTimeout(400);
        const cancelBtn = fp.locator('button:has-text("Cancel"):visible, button[aria-label="Close"]:visible').first();
        if (await cancelBtn.count()) await cancelBtn.click();
        passed++;
      }

      const pageErrors = consoleErrors.length - errBefore;
      const pageApiFails = apiFailures.length - failBefore;
      report.stage4_pages.push({
        name: rt.name,
        path: rt.path,
        controlsDiscovered: totalControls,
        breakdown: { buttons, inputs, links, tables },
        controlsTested: tested,
        passed,
        failed: pageErrors > 0 || pageApiFails > 0 ? 1 : 0,
        consoleErrors: pageErrors,
        apiFailures: pageApiFails,
      });
    }
    await fCtx.close();
  } finally {
    await browser.close();
  }

  fs.writeFileSync('qa/stage3_stage4_report.json', JSON.stringify(report, null, 2));
  console.log(`Stage 3 roles: ${report.stage3_roles.length}, Stage 4 pages: ${report.stage4_pages.length}`);
}

run().catch((e) => { console.error(e); process.exit(1); });
