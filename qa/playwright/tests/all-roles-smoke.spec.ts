import { test, expect } from '@playwright/test';
import { ALL_11_ROLES } from '../role-config/roles';

for (const role of ALL_11_ROLES) {
  test.describe(`Role Session: ${role.name}`, () => {
    test(`Login, verify badge, allowed routes & logout for ${role.name}`, async ({ page }) => {
      const email = process.env[role.envEmailKey];
      const password = process.env[role.envPassKey];
      test.skip(!email || !password, `Missing env credentials ${role.envEmailKey}/${role.envPassKey}`);

      await page.goto('/login');
      const skipBtn = page.getByRole('button', { name: /Skip/i });
      if (await skipBtn.isVisible().catch(() => false)) {
        await skipBtn.click();
      }

      await page.getByPlaceholder('username@humeench.com').fill(email!);
      await page.getByPlaceholder('Min. 8 character').fill(password!);
      await page.getByRole('button', { name: 'Login', exact: true }).click();

      await expect(page).toHaveURL(/\/$/, { timeout: 15000 });
      const badgeLocator = page.getByText(role.expectedBadge, { exact: false }).first();
      if (test.info().project.name === 'mobile-chromium') {
        await expect(badgeLocator).toBeAttached();
      } else {
        await expect(badgeLocator).toBeVisible();
      }

      for (const route of role.allowedRoutes) {
        await page.goto(route);
        await expect(page.locator('main')).toBeVisible();
      }

      const logoutBtn = page.getByTitle('Logout');
      if (await logoutBtn.isVisible().catch(() => false)) {
        await logoutBtn.click();
        await page.waitForURL('**/login');
      }
    });
  });
}
