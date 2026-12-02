import { test, expect } from '@playwright/test';
import * as fs from 'fs';

test.describe('Phase 2 CRM Workflows', () => {
  test('CRM page loads, checks duplicates, and exports real CSV', async ({ page }) => {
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

    // 1. Test real CSV Export
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Export CSV' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('crm_leads_report.csv');
    const filePath = await download.path();
    expect(filePath).toBeTruthy();
    const csvContent = fs.readFileSync(filePath!, 'utf-8');
    expect(csvContent).toContain('ID,Name,Company,Email,Phone,Status,Estimated Value');

    // 2. Test 3-step Personal / Social / Business Lead Form + Real Creation
    const uniqueBiz = `QA Synth ${Date.now()}`;
    await page.getByRole('button', { name: 'New Lead' }).click();
    const modal = page.locator('form');
    await modal.locator('input').nth(0).fill(uniqueBiz);
    await modal.locator('input').nth(1).fill('QA Contact');
    await page.getByRole('button', { name: 'Check Duplicate' }).click();
    await expect(page.getByText('No duplicates found')).toBeVisible();
    await page.getByRole('button', { name: 'Next' }).click();
    await expect(page.getByPlaceholder('https://instagram.com/...')).toBeVisible();
    await page.getByPlaceholder('https://instagram.com/...').fill('https://instagram.com/humeen_qa');
    await page.getByRole('button', { name: 'Next' }).click();
    await expect(page.getByText('Original Source')).toBeVisible();
    await page.getByRole('button', { name: 'Previous' }).click();
    await expect(page.getByPlaceholder('https://instagram.com/...')).toHaveValue('https://instagram.com/humeen_qa');
    await page.getByRole('button', { name: 'Next' }).click();
    await page.getByRole('button', { name: 'Save Lead' }).click();
    await expect(page.getByText(uniqueBiz).first()).toBeVisible();

    // Verify 15-stage Kanban & refresh persistence
    await page.reload();
    await expect(page.locator('main')).toBeVisible();
    await expect(page.getByText('Nurture / Future Opportunity')).toBeVisible();
    await page.getByRole('button', { name: 'Leads' }).click();
    await expect(page.getByText(uniqueBiz).first()).toBeVisible();

    // 3. Test Score Lead UI on Leads tab
    await page.getByRole('button', { name: 'Leads' }).click();
    const scoreBtn = page.getByRole('button', { name: 'Score' }).first();
    if (await scoreBtn.isVisible()) {
      await scoreBtn.click();
      await expect(page.getByText('85/100 · Hot')).toBeVisible();
    }

    // 4. Test Increment 3 Schedule Meeting UI & Future Opportunities Tab
    const meetBtn = page.getByRole('button', { name: 'Meet' }).first();
    if (await meetBtn.isVisible()) {
      await meetBtn.click();
      await page.getByRole('button', { name: 'Save Meeting' }).click();
      await expect(page.getByText('Meeting scheduled and synced to Calendar.')).toBeVisible();
    }
    await page.getByRole('button', { name: /Future Opportunities/ }).click();
    await expect(page.getByRole('columnheader', { name: 'Lost Reason' })).toBeVisible();

    // 5. Test Mark Lost Modal UI
    await page.getByRole('button', { name: /Leads/ }).click();
    const lostBtn = page.getByRole('button', { name: 'Lost' }).first();
    if (await lostBtn.isVisible()) {
      await lostBtn.click();
      await page.getByRole('button', { name: 'Confirm Lost' }).click();
      await expect(page.getByText('Lead marked as Lost.')).toBeVisible();
    }

    // 6. Test Increment 4 Proposals Tab & Proposal PDF Download
    await page.getByRole('button', { name: /Proposals/ }).click();
    await page.getByRole('button', { name: 'New Proposal' }).click();
    await page.getByRole('button', { name: 'Save Proposal' }).click();
    await expect(page.getByText('ERP Implementation').first()).toBeVisible();
    const pdfDlPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Download PDF' }).first().click();
    const pdfDl = await pdfDlPromise;
    expect(pdfDl.suggestedFilename()).toMatch(/\.pdf$/i);
    const pdfPath = await pdfDl.path();
    expect(fs.readFileSync(pdfPath!).subarray(0, 5).toString()).toBe('%PDF-');

    // 7. Test Customer 360° Modal
    await page.getByRole('button', { name: /Clients/ }).click();
    await page.getByRole('button', { name: '360° View' }).first().click();
    await expect(page.getByText(/Customer 360°/)).toBeVisible();
    await page.getByRole('button', { name: 'Close' }).click();

    // 8. Test Increment 5: Segments & 13 CRM Reports
    await page.getByRole('button', { name: /Segments/ }).click();
    await page.getByRole('button', { name: '+ New Segment' }).click();
    await page.locator('input').first().fill('E2E Segment');
    await page.getByRole('button', { name: 'Save Segment' }).click();
    await expect(page.getByText('E2E Segment').first()).toBeVisible();
    await page.getByRole('button', { name: 'Evaluate' }).first().click();
    await expect(page.getByText(/leads/).first()).toBeVisible();

    await page.getByRole('button', { name: '13 CRM Reports' }).click();
    await expect(page.getByText('13 Database-Backed CRM Reports')).toBeVisible();
  });
});
