import { expect, test } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { createProject } from './utils'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const plan = process.env.PLAYWRIGHT_JPD_PLAN_URL
const organization = process.env.PLAYWRIGHT_JPD_CUSTOMER ?? 'BCLC'

test.describe('Live JPD publish', () => {
  test.skip(!plan, 'Set PLAYWRIGHT_JPD_PLAN_URL to run live JPD coverage.')

  test('can validate and publish a change request to JPD', async ({ page }) => {
    test.setTimeout(120_000)

    await createProject(page, {
      name: `PW Live JPD ${Date.now()}`,
      summary: 'Live JPD publish integration test project.',
      projectType: 'change_request_discovery',
      creator: 'Playwright',
      organization,
      vertical: 'Cage Solutions',
      plan,
    })

    await page.getByRole('tab', { name: 'Source Materials' }).click()
    await page.getByRole('button', { name: 'New' }).click()
    await page.getByLabel('Title').fill('JPD live source notes')
    const fixturePath = path.resolve(__dirname, 'fixtures/source-notes.txt')
    await page.locator('input[type="file"]').last().setInputFiles(fixturePath)
    await page.getByRole('button', { name: 'Save' }).click()

    await page.getByRole('tab', { name: 'Outputs' }).click()

    await page.getByRole('button', { name: 'Validate PLAN' }).click()
    await expect(page.getByText(/PLAN is valid:/i)).toBeVisible({ timeout: 60_000 })

    await page.getByRole('button', { name: 'Publish to JPD' }).click()
    await expect(page.getByText(/Published to .* attachment/i)).toBeVisible({ timeout: 60_000 })
  })
})
