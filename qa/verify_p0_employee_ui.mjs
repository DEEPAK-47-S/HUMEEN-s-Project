import { chromium } from 'playwright';

const FRONTEND = 'https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app';

async function run() {
  const b = await chromium.launch({ headless: true });
  const p = await b.newPage();
  await p.goto(`${FRONTEND}/login`, { waitUntil: 'domcontentloaded' });
  await p.fill('input[type="email"], input[name="email"]', 'deepak@humeen.com');
  await p.fill('input[type="password"]', 'Admin@123');
  await p.locator('button:has-text("Skip")').click().catch(() => {});
  await p.click('button[type="submit"]', { force: true });
  await p.waitForURL((u) => !u.pathname.includes('/login'), { timeout: 20000 });

  await p.goto(`${FRONTEND}/employees`, { waitUntil: 'domcontentloaded' });
  await p.waitForSelector('button:has-text("New Employee Master Registration")', { timeout: 15000 });
  await p.click('button:has-text("New Employee Master Registration")');

  const ts = Date.now();
  const form = p.locator('form').last();
  await form.locator('input').nth(0).fill('QA');
  await form.locator('input').nth(1).fill(`Emp${ts}`);
  const emailIn = form.locator('input[type="email"]').first();
  if (await emailIn.count()) await emailIn.fill(`qa.emp.${ts}@example.com`);

  const [resp] = await Promise.all([
    p.waitForResponse((r) => r.url().includes('/employees') && r.request().method() === 'POST', { timeout: 15000 }),
    form.locator('button[type="submit"]').first().click(),
  ]);
  const status = resp.status();
  const body = await resp.json().catch(() => ({}));
  console.log('POST /employees status:', status, 'employee_code:', body.employee_code);
  await p.reload({ waitUntil: 'domcontentloaded' });
  await p.waitForTimeout(2000);
  const persisted = (await p.textContent('body'))?.includes(`Emp${ts}`);
  console.log('Persisted after reload:', Boolean(persisted));
  await b.close();
  if (status !== 200 && status !== 201) process.exit(1);
}

run().catch((e) => { console.error(e); process.exit(1); });
