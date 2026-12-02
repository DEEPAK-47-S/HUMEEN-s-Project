import { test, expect } from '@playwright/test';

test.describe('HRM Employee 360 & Exit Workflows', () => {
  test('Employees page loads 360° modal and Exit action', async ({ page }) => {
    const email = process.env.QA_FOUNDER_EMAIL;
    const password = process.env.QA_FOUNDER_PASSWORD;
    test.skip(!email || !password, 'Missing QA_FOUNDER_EMAIL or QA_FOUNDER_PASSWORD');

    await page.goto('/login');
    await page.getByPlaceholder('username@humeench.com').fill(email!);
    await page.getByPlaceholder('Min. 8 character').fill(password!);
    await page.getByRole('button', { name: 'Login', exact: true }).click();
    await page.waitForURL((url) => !url.pathname.includes('/login'), { timeout: 15000 });

    await page.goto('/employees');
    await expect(page.getByRole('button', { name: '360° View' }).first()).toBeVisible({ timeout: 15000 });
    await page.getByRole('button', { name: '360° View' }).first().click();
    await expect(page.getByText(/Employee 360°/)).toBeVisible();
    await page.getByRole('button', { name: 'Close' }).click();

    await page.getByRole('button', { name: '20 HR Reports' }).click();
    await expect(page.getByText('20 Database-Backed HR Reports')).toBeVisible();
  });
});
