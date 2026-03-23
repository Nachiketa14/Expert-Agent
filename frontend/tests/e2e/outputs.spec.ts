import { expect, test } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { createProject } from './utils'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const runLiveAi = process.env.PLAYWRIGHT_LIVE_AI === '1'

test.describe('Outputs', () => {
  test('shows key artifact controls from project context', async ({ page }) => {
    await createProject(page, {
      name: `PW Outputs ${Date.now()}`,
      summary: 'Project for output generation testing.',
    })

    await page.getByRole('tab', { name: 'Source Materials' }).click()
    await page.getByRole('button', { name: 'New' }).click()
    await page.getByLabel('Title').fill('Output source notes')
    const fixturePath = path.resolve(__dirname, 'fixtures/source-notes.txt')
    await page.locator('input[type="file"]').last().setInputFiles(fixturePath)
    await page.getByRole('button', { name: 'Save' }).click()

    await page.getByRole('tab', { name: 'Outputs' }).click()

    const executiveCard = page.locator('.session-card').filter({ has: page.getByText('Executive summary') }).first()
    await expect(executiveCard.getByRole('button', { name: 'Update artifact' })).toBeVisible()
    await expect(executiveCard.getByRole('button', { name: 'Delete' })).toBeVisible()

    const productBriefCard = page.locator('.session-card').filter({ has: page.getByText('Product brief') }).first()
    await expect(productBriefCard.getByRole('button', { name: 'Update artifact' })).toBeVisible()

    if (runLiveAi) {
      await executiveCard.getByRole('button', { name: 'Update artifact' }).click()
      await expect(executiveCard.getByText(/Last generated/i)).toBeVisible()
      await expect(executiveCard.getByRole('button', { name: 'Download' })).toBeVisible()
    }
  })
})
