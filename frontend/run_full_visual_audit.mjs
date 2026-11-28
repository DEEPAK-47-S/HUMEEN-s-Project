import { chromium } from 'playwright-core';
import fs from 'fs';
import path from 'path';

const BASE_URL = 'http://127.0.0.1:5173';

const VIEWPORTS = [
  { name: 'desktop_1440', width: 1440, height: 900 },
  { name: 'laptop_1366', width: 1366, height: 768 },
  { name: 'tablet_768', width: 768, height: 1024 },
  { name: 'mobile_390', width: 390, height: 844 }
];

const ROUTES = [
  '/',
  '/login',
  '/companies',
  '/finance',
  '/payroll',
  '/procurement',
  '/assets',
  '/portal',
  '/communication',
  '/calendar',
  '/support',
  '/it',
  '/documents',
  '/analytics',
  '/employees',
  '/recruitment',
  '/attendance',
  '/leaves',
  '/performance',
  '/crm',
  '/crm/leads',
  '/crm/pipeline',
  '/crm/clients',
  '/projects',
  '/work-reports',
  '/automation',
  '/founder',
  '/founder/ai-config',
  '/founder/lead-automation',
  '/founder/workflows',
  '/founder/operations',
  '/founder/schedules',
  '/founder/agents',
  '/founder/chat',
  '/founder/approvals',
  '/founder/usage',
  '/founder/executions',
  '/founder/health',
  '/founder/voice'
];

async function run() {
  console.log('--- STARTING PLAYWRIGHT MULTI-VIEWPORT VERIFICATION ---');
  const browser = await chromium.launch({ channel: 'msedge', headless: true });
  const results = {
    timestamp: new Date().toISOString(),
    routes: {},
    responsive: {},
    images: { total: 0, broken: 0, broken_urls: [] },
    mobile_nav_verified: {},
    desktop_sidebar_verified: {},
    horizontal_overflow_issues: []
  };

  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  // 1. Login with correct humeen credentials
  console.log('Logging in with founder credentials...');
  await page.goto(`${BASE_URL}/login`, { waitUntil: 'networkidle' });
  await page.waitForSelector('input[type="email"]');
  await page.fill('input[type="email"]', 'founder@humeen.com');
  await page.fill('input[type="password"]', 'founder12345');
  await page.click('button[type="submit"]');
  await page.waitForTimeout(2000);

  const token = await page.evaluate(() => localStorage.getItem('humeen_token'));
  console.log('Login success (humeen_token):', !!token, 'Current URL:', page.url());

  // 2. Test Desktop Routes (1440px)
  console.log('\n[Phase 1] Testing all 39 routes at 1440px desktop...');
  for (const r of ROUTES) {
    try {
      await page.goto(`${BASE_URL}${r}`, { waitUntil: 'networkidle', timeout: 12000 });
      await page.waitForTimeout(400);

      const pageInfo = await page.evaluate(() => {
        const bodyText = document.body.innerText.trim();
        const hasHorizontalScroll = document.documentElement.scrollWidth > window.innerWidth;
        const images = Array.from(document.querySelectorAll('img'));
        const brokenImgs = images.filter(img => !img.complete || img.naturalWidth === 0).map(img => img.src);
        
        // Count cards, headings, and theme indicators
        const bgWhiteCount = document.querySelectorAll('.bg-white, [class*="bg-slate-50"], [class*="bg-gray-50"]').length;
        const blueElements = document.querySelectorAll('[class*="blue-600"], [class*="blue-700"], [class*="bg-primary"], [class*="text-primary"], [class*="border-blue"]').length;
        const headings = Array.from(document.querySelectorAll('h1, h2, h3, [role="heading"]')).map(h => h.innerText.trim()).filter(Boolean);

        return {
          charCount: bodyText.length,
          snippet: bodyText.slice(0, 70).replace(/\s+/g, ' '),
          headings: headings.slice(0, 3),
          hasHorizontalScroll,
          imagesCount: images.length,
          brokenImgs,
          bgWhiteCount,
          blueElements
        };
      });

      results.routes[r] = {
        status: pageInfo.charCount > 50 ? 'RENDERED' : 'MINIMAL_OR_BLANK',
        snippet: pageInfo.snippet,
        headings: pageInfo.headings,
        hasHorizontalScroll: pageInfo.hasHorizontalScroll,
        white_blue_theme_score: pageInfo.bgWhiteCount + pageInfo.blueElements,
        imagesCount: pageInfo.imagesCount
      };

      if (pageInfo.brokenImgs.length > 0) {
        results.images.broken += pageInfo.brokenImgs.length;
        results.images.broken_urls.push(...pageInfo.brokenImgs);
      }
      results.images.total += pageInfo.imagesCount;

      console.log(`  ✓ [1440px] ${r.padEnd(26)} -> Headings: [${pageInfo.headings.join(' | ')}] | Chars: ${pageInfo.charCount}`);
    } catch (err) {
      results.routes[r] = { status: 'ERROR', error: err.message };
      console.log(`  ✗ [1440px] ${r.padEnd(26)} -> ERROR: ${err.message}`);
    }
  }

  // 3. Test Responsive Viewports (1366px, 768px, 390px)
  const keyPages = ['/', '/login', '/crm', '/projects', '/attendance', '/founder', '/leaves', '/finance', '/founder/agents'];
  for (const vp of VIEWPORTS) {
    console.log(`\n[Phase 2] Testing Viewport: ${vp.name} (${vp.width}x${vp.height})...`);
    results.responsive[vp.name] = {};
    await page.setViewportSize({ width: vp.width, height: vp.height });

    for (const kp of keyPages) {
      try {
        await page.goto(`${BASE_URL}${kp}`, { waitUntil: 'networkidle', timeout: 10000 });
        await page.waitForTimeout(300);

        const check = await page.evaluate((vpWidth) => {
          const hasHScroll = document.documentElement.scrollWidth > vpWidth + 1;
          const hasMobileNav = !!document.querySelector('nav.fixed.bottom-0');
          const hasSidebar = !!document.querySelector('aside');
          const bodyText = document.body.innerText.trim();

          return {
            rendered: bodyText.length > 30,
            hasHScroll,
            hasMobileNav,
            hasSidebar,
            charCount: bodyText.length
          };
        }, vp.width);

        results.responsive[vp.name][kp] = check;
        if (check.hasHScroll) {
          results.horizontal_overflow_issues.push({ viewport: vp.name, route: kp });
        }
        console.log(`  [${vp.name}] ${kp.padEnd(20)} -> Rendered: ${check.rendered}, HScroll: ${check.hasHScroll}, MobileNav: ${check.hasMobileNav}, Sidebar: ${check.hasSidebar}`);
      } catch (e) {
        results.responsive[vp.name][kp] = { error: e.message };
      }
    }
  }

  // 4. Verify Mobile Bottom Nav & Drawer interactions on 390px
  console.log('\n[Phase 3] Testing Mobile Bottom Nav & More Drawer on 390px...');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(600);

  const mobileNavTest = await page.evaluate(async () => {
    const bottomNav = document.querySelector('nav.fixed.bottom-0');
    if (!bottomNav) return { bottomNavFound: false };

    // Find 'More' button in bottom navigation
    const buttons = Array.from(bottomNav.querySelectorAll('button'));
    const moreBtn = buttons.find(b => b.innerText.includes('More'));
    if (!moreBtn) return { bottomNavFound: true, moreBtnFound: false };

    moreBtn.click();
    await new Promise(r => setTimeout(r, 500));

    // Check if drawer opened
    const drawer = document.querySelector('[role="dialog"]') || Array.from(document.querySelectorAll('h3, h2, div')).some(d => d.innerText && d.innerText.includes('All ERP Modules'));
    const moduleLinks = document.querySelectorAll('button, a').length;

    return {
      bottomNavFound: true,
      moreBtnFound: true,
      drawerOpened: !!drawer,
      interactiveElementsCount: moduleLinks
    };
  });

  results.mobile_nav_verified = mobileNavTest;
  console.log('Mobile Nav & Drawer verification result:', mobileNavTest);

  // 5. Verify Desktop Sidebar collapse/expand on 1440px
  console.log('\n[Phase 4] Testing Desktop Sidebar Toggle on 1440px...');
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(600);

  const sidebarTest = await page.evaluate(async () => {
    const aside = document.querySelector('aside');
    if (!aside) return { asideFound: false };
    const initialWidth = Math.round(aside.getBoundingClientRect().width);

    // Look for toggle button (lucide chevron/panel button)
    const toggleBtn = aside.querySelector('button');
    if (toggleBtn) {
      toggleBtn.click();
      await new Promise(r => setTimeout(r, 400));
      const collapsedWidth = Math.round(aside.getBoundingClientRect().width);
      return {
        asideFound: true,
        initialWidth,
        collapsedWidth,
        toggled: initialWidth !== collapsedWidth
      };
    }
    return { asideFound: true, initialWidth, toggleBtn: false };
  });

  results.desktop_sidebar_verified = sidebarTest;
  console.log('Desktop Sidebar toggle result:', sidebarTest);

  await browser.close();
  fs.writeFileSync('playwright_comprehensive_verification.json', JSON.stringify(results, null, 2));
  console.log('\n--- VERIFICATION COMPLETE: Results saved to frontend/playwright_comprehensive_verification.json ---');
}

run().catch(err => {
  console.error('Fatal runner error:', err);
  process.exit(1);
});
