import { test, expect } from '@playwright/test';

test.describe('Project Manager Portal Workflows', () => {
  test('Projects page loads and displays project list/dashboard', async ({ page }) => {
    const email = process.env.QA_FOUNDER_EMAIL;
    const password = process.env.QA_FOUNDER_PASSWORD;
    test.skip(!email || !password, 'Missing QA_FOUNDER_EMAIL or QA_FOUNDER_PASSWORD');

    await page.goto('/login');
    await page.getByPlaceholder('username@humeench.com').fill(email!);
    await page.getByPlaceholder('Min. 8 character').fill(password!);
    await page.getByRole('button', { name: 'Login', exact: true }).click();
    await page.waitForURL((url) => !url.pathname.includes('/login'), { timeout: 15000 });

    await page.goto('/projects');
    await expect(page.getByRole('heading', { name: /Project/i }).first()).toBeVisible({ timeout: 15000 });
  });
});
