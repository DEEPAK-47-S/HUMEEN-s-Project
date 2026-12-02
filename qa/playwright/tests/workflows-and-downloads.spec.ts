import { test, expect } from '@playwright/test';

test.describe('Founder Core Workflows & Real Downloads', () => {
  test('Founder analytics, procurement KPIs, automation & payslip download', async ({ page }) => {
    const email = process.env.QA_FOUNDER_EMAIL;
    const password = process.env.QA_FOUNDER_PASSWORD;
    test.skip(!email || !password, 'Missing QA_FOUNDER_EMAIL / QA_FOUNDER_PASSWORD');

    await page.goto('/login');
    await page.getByPlaceholder('username@humeench.com').fill(email!);
    await page.getByPlaceholder('Min. 8 character').fill(password!);
    await page.getByRole('button', { name: 'Login', exact: true }).click();
    await page.waitForURL('**/');

    // Verify Founder Analytics CSV download
    const [csvDownload] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('button', { name: /CSV \/ Excel/i }).click(),
    ]);
    expect(csvDownload.suggestedFilename()).toContain('humeen-founder-analytics');

    // Verify /automation loads without error banner
    await page.goto('/automation');
    await expect(page.getByText('Autonomous Workflow Operations')).toBeVisible();
    await expect(page.getByText('Failed to load workflow data')).toHaveCount(0);

    // Verify /procurement has no undefined/NaN
    await page.goto('/procurement');
    await expect(page.getByText('Procurement & Vendor Management')).toBeVisible();
    await expect(page.getByText(/\bundefined\b/)).toHaveCount(0);
    await expect(page.getByText(/\bNaN\b/)).toHaveCount(0);

    // Verify /payroll real payslip download
    await page.goto('/payroll');
    const [payslipDownload] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('button', { name: /Payslip PDF/i }).first().click(),
    ]);
    expect(payslipDownload.suggestedFilename()).toMatch(/^payslip-/);
  });
});
