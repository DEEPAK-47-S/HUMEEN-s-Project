import { chromium } from 'playwright';

const FRONTEND = 'https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app';
const ROUTES = ['/crm', '/projects', '/work-reports', '/companies', '/employees', '/attendance', '/finance'];

async function run() {
  const b = await chromium.launch({ headless: true });
  const p = await b.newPage();
  const errs = {};
  let cur = '';
  p.on('console', (m) => {
    if (m.type() === 'error') {
      errs[cur] = errs[cur] || [];
      errs[cur].push(m.text());
    }
  });
  await p.goto(`${FRONTEND}/login`, { waitUntil: 'domcontentloaded' });
  await p.fill('input[type="email"], input[name="email"]', 'deepak@humeen.com');
  await p.fill('input[type="password"]', 'Admin@123');
  await p.locator('button:has-text("Skip")').click().catch(() => {});
  await p.click('button[type="submit"]', { force: true });
  await p.waitForFunction(() => !window.location.pathname.includes('/login'), { timeout: 20000 });

  for (const rt of ROUTES) {
    cur = rt;
    await p.goto(`${FRONTEND}${rt}`, { waitUntil: 'domcontentloaded', timeout: 25000 });
    await p.waitForTimeout(800);
    console.log(rt, 'loaded, errs:', (errs[rt] || []).length, (errs[rt] || [])[0] || 'NONE');
  }
  await b.close();
}

run().catch((e) => { console.error(e); process.exit(1); });
