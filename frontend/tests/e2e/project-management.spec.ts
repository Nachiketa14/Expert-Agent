import { expect, test } from '@playwright/test'

import { createProject } from './utils'

test.describe('Project management', () => {
  test('can edit and delete a project', async ({ page }) => {
    const { name } = await createProject(page, {
      name: `PW Manage ${Date.now()}`,
      summary: 'Initial summary for project management test.',
    })

    await page.getByRole('button', { name: 'Edit' }).click()
    await page.getByLabel('Summary').fill('Updated summary from Playwright.')
    await page.getByRole('button', { name: /Save changes/i }).click()
    await expect(page.getByText('Updated summary from Playwright.')).toBeVisible()

    page.once('dialog', (dialog) => dialog.accept())
    await page.getByRole('button', { name: 'Edit' }).click()
    await page.getByRole('button', { name: /Delete project/i }).click()

    await expect(page.getByRole('heading', { name: 'Projects' })).toBeVisible()
    await expect(page.getByText(name)).toHaveCount(0)
  })
})
