import { chromium } from 'playwright';
import fs from 'fs';

const FRONTEND = 'https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app';
const API = 'https://fastapi-backend-production-d56af28a.up.railway.app/api/v1';
const creds = JSON.parse(fs.readFileSync('qa/.qa_credentials.json', 'utf8')).accounts;

async function loginClient(browser, acc, viewport = { width: 1280, height: 800 }) {
  const ctx = await browser.newContext({ viewport });
  const page = await ctx.newPage();
  let token = null;
  page.on('response', async (r) => {
    if (r.url().includes('/auth/login') && r.status() === 200) {
      const body = await r.json().catch(() => ({}));
      if (body.access_token) token = body.access_token;
    }
  });
  await page.goto(`${FRONTEND}/login`, { waitUntil: 'domcontentloaded' });
  await page.fill('input[type="email"], input[name="email"]', acc.email);
  await page.fill('input[type="password"]', acc.password);
  await page.locator('button:has-text("Skip")').click().catch(() => {});
  await page.click('button[type="submit"]', { force: true });
  await page.waitForFunction(() => !window.location.pathname.includes('/login'), { timeout: 20000 });
  return { ctx, page, token };
}

async function run() {
  const browser = await chromium.launch({ headless: true });
  const results = {};
  try {
    const a = await loginClient(browser, creds.client_a);
    const b = await loginClient(browser, creds.client_b);

    // 1. Projects page isolation
    await a.page.goto(`${FRONTEND}/projects`, { waitUntil: 'domcontentloaded' });
    await a.page.waitForTimeout(1500);
    const aProjText = (await a.page.textContent('body')) || '';
    results.clientA_sees_own_project = aProjText.includes('QA-CLIENT-A-PROJECT');
    results.clientA_blocked_from_B_project_UI = !aProjText.includes('QA-CLIENT-B-PROJECT');

    await b.page.goto(`${FRONTEND}/projects`, { waitUntil: 'domcontentloaded' });
    await b.page.waitForTimeout(1500);
    const bProjText = (await b.page.textContent('body')) || '';
    results.clientB_sees_own_project = bProjText.includes('QA-CLIENT-B-PROJECT');
    results.clientB_blocked_from_A_project_UI = !bProjText.includes('QA-CLIENT-A-PROJECT');

    // 2. Portal page + refresh persistence
    await a.page.goto(`${FRONTEND}/portal`, { waitUntil: 'domcontentloaded' });
    await a.page.reload({ waitUntil: 'domcontentloaded' });
    await a.page.waitForTimeout(1000);
    results.clientA_portal_persists = !a.page.url().includes('/login');

    // 3. Mobile viewport on /portal
    await a.page.setViewportSize({ width: 390, height: 844 });
    await a.page.waitForTimeout(500);
    results.clientA_portal_mobile_ok = !a.page.url().includes('/login');

    // 4. Direct API IDOR & RBAC checks using captured tokens
    const apiCheck = async (tok, path) => {
      const r = await fetch(`${API}${path}`, { headers: { Authorization: `Bearer ${tok}` } });
      return r.status;
    };
    const aProjs = await (await fetch(`${API}/projects`, { headers: { Authorization: `Bearer ${a.token}` } })).json();
    const bProjs = await (await fetch(`${API}/projects`, { headers: { Authorization: `Bearer ${b.token}` } })).json();
    const aProjId = aProjs[0]?.id;
    const bProjId = bProjs[0]?.id;

    results.clientA_to_B_project_API = bProjId ? await apiCheck(a.token, `/projects/${bProjId}`) : 'NO_ID';
    results.clientB_to_A_project_API = aProjId ? await apiCheck(b.token, `/projects/${aProjId}`) : 'NO_ID';
    results.clientA_employees_API = await apiCheck(a.token, '/employees');
    results.clientB_employees_API = await apiCheck(b.token, '/employees');
    results.clientA_founder_analytics_API = await apiCheck(a.token, '/dashboard/founder-analytics?period=monthly');
    results.clientB_founder_analytics_API = await apiCheck(b.token, '/dashboard/founder-analytics?period=monthly');
    results.clientA_invoices_API = await apiCheck(a.token, '/finance/invoices');
    results.clientB_tickets_API = await apiCheck(b.token, '/support/tickets');

    await a.ctx.close();
    await b.ctx.close();
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify(results, null, 2));
}

run().catch((e) => { console.error(e); process.exit(1); });
