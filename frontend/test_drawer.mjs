import { chromium } from 'playwright-core';

async function testDrawer() {
  const browser = await chromium.launch({ channel: 'msedge', headless: true });
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await context.newPage();

  await page.goto('http://127.0.0.1:5173/login', { waitUntil: 'networkidle' });
  await page.fill('input[type="email"]', 'founder@humeen.com');
  await page.fill('input[type="password"]', 'founder12345');
  await page.click('button[type="submit"]');
  await page.waitForTimeout(2000);

  console.log('Post login URL:', page.url());

  // Find More button
  const moreBtn = page.locator('button[aria-label="Open full module menu"]');
  console.log('More button count:', await moreBtn.count());
  await moreBtn.click();
  await page.waitForTimeout(600);

  const drawerHeader = page.locator('text=18 Modules');
  console.log('Drawer "18 Modules" badge visible:', await drawerHeader.isVisible());

  const drawerLinks = await page.locator('div.relative.ml-auto a').count();
  console.log('Drawer Navigation links count:', drawerLinks);

  // Check sidebar visibility on mobile
  const sidebar = page.locator('aside');
  console.log('Sidebar bounding box on 390px mobile:', await sidebar.boundingBox());
  const isSidebarVisible = await sidebar.isVisible();
  console.log('Sidebar isVisible on mobile (should be false):', isSidebarVisible);

  await browser.close();
}

testDrawer();
