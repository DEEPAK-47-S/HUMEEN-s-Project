import { chromium } from 'playwright';
import crypto from 'crypto';

const FRONTEND = 'https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app';

async function run() {
  const b = await chromium.launch({ headless: true });
  const ctx = await b.newContext({ viewport: { width: 1280, height: 800 } });
  const p = await ctx.newPage();

  // 1. Login as Founder
  await p.goto(`${FRONTEND}/login`, { waitUntil: 'domcontentloaded' });
  await p.fill('input[type="email"], input[name="email"]', 'deepak@humeen.com');
  await p.fill('input[type="password"]', 'Admin@123');
  await p.locator('button:has-text("Skip")').click().catch(() => {});
  await p.click('button[type="submit"]', { force: true });
  await p.waitForURL((u) => !u.pathname.includes('/login'), { timeout: 20000 });

  // 2. Open Employees -> New Employee Master Registration
  await p.goto(`${FRONTEND}/employees`, { waitUntil: 'domcontentloaded' });
  await p.waitForSelector('button:has-text("New Employee Master Registration")', { timeout: 15000 });
  await p.click('button:has-text("New Employee Master Registration")');

  const ts = Date.now();
  const newEmail = `qa.newemp.${ts}@example.com`;
  const tempPw = `Qa!${crypto.randomBytes(6).toString('hex')}9`;
  const form = p.locator('form').last();
  await form.locator('input').nth(0).fill('QA');
  await form.locator('input').nth(1).fill(`WaveA${ts}`);
  await form.locator('input[type="email"]').first().fill(newEmail);

  // Fill Login Username, Temp Password, Confirm Password
  const pwInputs = form.locator('input[type="password"]');
  const pwCount = await pwInputs.count();
  for (let i = 0; i < pwCount; i++) {
    await pwInputs.nth(i).fill(tempPw);
  }
  await form.evaluate((f) => {
    for (const el of f.querySelectorAll('input[required]')) {
      if (!el.value) el.value = el.type === 'email' ? 'qa@example.com' : el.type === 'date' ? '2026-12-03' : '9876543210';
    }
  });

  const [resp] = await Promise.all([
    p.waitForResponse((r) => r.url().endsWith('/employees') && r.request().method() === 'POST', { timeout: 15000 }),
    form.locator('button:has-text("Complete & Submit Master Profile")').click(),
  ]);
  const createStatus = resp.status();
  const createBody = await resp.json().catch(() => ({}));
  console.log('POST /employees status:', createStatus, 'user_id:', createBody.user_id, 'email:', createBody.email);
  if (createStatus !== 200 && createStatus !== 201) {
    console.log('Create error:', await resp.text());
    await b.close();
    process.exit(1);
  }

  // 3. Open fresh browser context and login as newly created Employee
  const empCtx = await b.newContext({ viewport: { width: 1280, height: 800 } });
  const ep = await empCtx.newPage();
  await ep.goto(`${FRONTEND}/login`, { waitUntil: 'domcontentloaded' });
  await ep.fill('input[type="email"], input[name="email"]', newEmail);
  await ep.fill('input[type="password"]', tempPw);
  await ep.locator('button:has-text("Skip")').click().catch(() => {});
  ep.on('response', async (r) => {
    if (r.url().includes('/auth/login')) {
      console.log('EMP LOGIN STATUS:', r.status(), await r.text().catch(() => ''));
    }
  });
  await ep.click('button[type="submit"]', { force: true });
  await ep.waitForFunction(() => !window.location.pathname.includes('/login'), { timeout: 20000 });
  const landedUrl = ep.url();
  await ep.reload({ waitUntil: 'domcontentloaded' });
  await ep.waitForTimeout(1000);
  const persisted = !ep.url().includes('/login');

  console.log('New Employee Login OK:', true, 'landedUrl:', landedUrl, 'persistedAfterReload:', persisted);
  await empCtx.close();
  await b.close();
  if (!persisted) process.exit(1);
}

run().catch((e) => { console.error(e); process.exit(1); });
