import { chromium } from 'playwright';

const FRONTEND = 'https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app';
const ROUTES = [
  '/', '/companies', '/crm', '/projects', '/work-reports', '/employees',
  '/recruitment', '/attendance', '/leaves', '/performance', '/payroll',
  '/finance', '/procurement', '/assets', '/portal', '/documents',
  '/communication', '/calendar', '/support', '/it', '/analytics',
  '/settings', '/founder', '/founder/workflows'
];
const VIEWPORTS = [
  { name: 'desktop', width: 1366, height: 768 },
  { name: 'tablet', width: 768, height: 1024 },
  { name: 'mobile', width: 390, height: 844 },
];

async function run() {
  const b = await chromium.launch({ headless: true });
  const issues = [];
  for (const vp of VIEWPORTS) {
    const ctx = await b.newContext({ viewport: { width: vp.width, height: vp.height } });
    const p = await ctx.newPage();
    await p.goto(`${FRONTEND}/login`, { waitUntil: 'domcontentloaded' });
    await p.fill('input[type="email"], input[name="email"]', 'deepak@humeen.com');
    await p.fill('input[type="password"]', 'Admin@123');
    await p.locator('button:has-text("Skip")').click().catch(() => {});
    await p.click('button[type="submit"]', { force: true });
    await p.waitForFunction(() => !window.location.pathname.includes('/login'), { timeout: 20000 });

    for (const rt of ROUTES) {
      await p.goto(`${FRONTEND}${rt}`, { waitUntil: 'domcontentloaded' });
      await p.waitForTimeout(400);
      const overflow = await p.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
      if (overflow) issues.push(`${vp.name} ${rt}: horizontal overflow`);
    }
    await ctx.close();
  }
  await b.close();
  console.log('Responsive check complete. Viewports:', VIEWPORTS.length, 'Routes/vp:', ROUTES.length, 'Overflow issues:', issues.length);
  if (issues.length) console.log(issues.join('\n'));
}

run().catch((e) => { console.error(e); process.exit(1); });
