import { chromium } from 'playwright-core';

const BASE_URL = 'http://127.0.0.1:5173';

const INTERACTIVE_ROUTES = [
  '/',
  '/finance',
  '/payroll',
  '/procurement',
  '/documents',
  '/crm',
  '/projects',
  '/leaves',
  '/attendance',
  '/founder',
  '/founder/approvals'
];

async function testButtons() {
  console.log('--- STARTING ALL-BUTTON INTERACTION TEST ---');
  const browser = await chromium.launch({ channel: 'msedge', headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  // Login
  await page.goto(`${BASE_URL}/login`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(3200); // Past splash
  await page.fill('input[type="email"]', 'founder@humeen.com');
  await page.fill('input[type="password"]', 'founder12345');
  await page.click('button[type="submit"]');
  await page.waitForTimeout(2000);

  const buttonResults = [];

  for (const r of INTERACTIVE_ROUTES) {
    try {
      await page.goto(`${BASE_URL}${r}`, { waitUntil: 'networkidle', timeout: 10000 });
      await page.waitForTimeout(400);

      const buttons = await page.$$eval('button', (btns) => {
        return btns
          .filter(b => b.offsetWidth > 0 && b.offsetHeight > 0 && !b.disabled)
          .map(b => b.innerText.trim())
          .filter(Boolean);
      });

      console.log(`[Route: ${r}] Found ${buttons.length} active buttons: [${buttons.slice(0, 5).join(', ')}]`);

      // Test specific actionable buttons
      if (r === '/finance') {
        const createBtn = page.locator('button:has-text("Create Invoice")');
        if (await createBtn.count() > 0) {
          await createBtn.click();
          await page.waitForTimeout(300);
          const modalVisible = await page.locator('text=Generate New Client Invoice').isVisible();
          console.log('  -> Finance "Create Invoice" modal opened:', modalVisible);
          buttonResults.push({ route: r, action: 'Create Invoice', result: modalVisible ? 'SUCCESS' : 'FAILED' });
          await page.click('button:has-text("Cancel")');
        }
      } else if (r === '/payroll') {
        const runBtn = page.locator('button:has-text("Run Payroll Cycle")');
        if (await runBtn.count() > 0) {
          await runBtn.click();
          await page.waitForTimeout(1000);
          const alertVisible = await page.locator('text=Payroll cycle for').isVisible();
          console.log('  -> Payroll "Run Payroll Cycle" alert triggered:', alertVisible);
          buttonResults.push({ route: r, action: 'Run Payroll Cycle', result: alertVisible ? 'SUCCESS' : 'FAILED' });
        }
      } else if (r === '/procurement') {
        const poBtn = page.locator('button:has-text("New Purchase Request")');
        if (await poBtn.count() > 0) {
          await poBtn.click();
          await page.waitForTimeout(300);
          const modalVisible = await page.locator('text=Raise Purchase Request').isVisible();
          console.log('  -> Procurement "New Purchase Request" modal opened:', modalVisible);
          buttonResults.push({ route: r, action: 'New Purchase Request', result: modalVisible ? 'SUCCESS' : 'FAILED' });
          await page.click('button:has-text("Cancel")');
        }
      } else if (r === '/documents') {
        const upBtn = page.locator('button:has-text("Upload Document")');
        if (await upBtn.count() > 0) {
          await upBtn.click();
          await page.waitForTimeout(300);
          const modalVisible = await page.locator('text=Upload Secure Record to Vault').isVisible();
          console.log('  -> Documents "Upload Document" modal opened:', modalVisible);
          buttonResults.push({ route: r, action: 'Upload Document', result: modalVisible ? 'SUCCESS' : 'FAILED' });
          await page.click('button:has-text("Cancel")');
        }
      }
    } catch (e) {
      console.error(`Error on route ${r}:`, e.message);
    }
  }

  await browser.close();
  console.log('\n--- BUTTON TEST SUMMARY ---');
  console.log(JSON.stringify(buttonResults, null, 2));
}

testButtons().catch(err => {
  console.error('Fatal testButtons error:', err);
  process.exit(1);
});
