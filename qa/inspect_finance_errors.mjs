import { chromium } from 'playwright';

const FRONTEND = 'https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app';

async function run() {
  const b = await chromium.launch({ headless: true });
  const p = await b.newPage();
  p.on('console', (m) => { if (m.type() === 'error') console.log('CONSOLE_ERR:', m.text()); });
  p.on('response', (r) => { if (r.status() >= 400) console.log('HTTP_ERR:', r.status(), r.url()); });

  await p.goto(`${FRONTEND}/login`, { waitUntil: 'domcontentloaded' });
  await p.fill('input[type="email"], input[name="email"]', 'deepak@humeen.com');
  await p.fill('input[type="password"]', 'Admin@123');
  await p.locator('button:has-text("Skip")').click().catch(() => {});
  await p.click('button[type="submit"]', { force: true });
  await p.waitForFunction(() => !window.location.pathname.includes('/login'), { timeout: 20000 });

  await p.goto(`${FRONTEND}/finance`, { waitUntil: 'domcontentloaded' });
  await p.waitForTimeout(1000);
  const btns = p.locator('main button:visible');
  const c = Math.min(await btns.count(), 12);
  for (let i = 0; i < c; i++) {
    const txt = (await btns.nth(i).textContent({ timeout: 1500 }).catch(() => '')) || '';
    if (!txt || /delete|submit|save|confirm/i.test(txt)) continue;
    await btns.nth(i).click({ timeout: 2000 }).catch(() => {});
    await p.waitForTimeout(300);
    const cancel = p.locator('button:has-text("Cancel"):visible').first();
    if (await cancel.count()) await cancel.click().catch(() => {});
  }
  await b.close();
}

run().catch((e) => { console.error(e); process.exit(1); });
