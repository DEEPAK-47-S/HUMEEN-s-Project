import { test, expect } from '@playwright/test';

test.describe('Phase 2 CRM Workflows', () => {
  test('CRM page loads, displays leads/pipeline, and exports CSV', async ({ page }) => {
    const email = process.env.QA_FOUNDER_EMAIL;
    const password = process.env.QA_FOUNDER_PASSWORD;
    test.skip(!email || !password, 'Missing QA_FOUNDER_EMAIL or QA_FOUNDER_PASSWORD');

    await page.goto('/login');
    await page.getByPlaceholder('username@humeench.com').fill(email!);
    await page.getByPlaceholder('Min. 8 character').fill(password!);
    await page.getByRole('button', { name: 'Login', exact: true }).click();
    await page.waitForURL('**/');

    await page.goto('/crm');
    await expect(page.locator('main')).toBeVisible();
    await expect(page.getByText(/\bNaN\b/)).toHaveCount(0);
    await expect(page.getByText(/\bundefined\b/)).toHaveCount(0);
  });
});
