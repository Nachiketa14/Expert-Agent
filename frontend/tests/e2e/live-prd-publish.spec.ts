import { expect, test } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { createProject } from './utils'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const runLiveAi = process.env.PLAYWRIGHT_LIVE_AI === '1'
const confluenceDestination = process.env.PLAYWRIGHT_CONFLUENCE_DESTINATION_URL

test.describe('Live PRD publish', () => {
  test.skip(!runLiveAi || !confluenceDestination, 'Set PLAYWRIGHT_LIVE_AI=1 and PLAYWRIGHT_CONFLUENCE_DESTINATION_URL to run live Confluence publish coverage.')

  test('can synthesize and publish a PRD to Confluence', async ({ page }) => {
    test.setTimeout(180_000)

    await createProject(page, {
      name: `PW Live PRD ${Date.now()}`,
      summary: 'Live PRD publish integration test project.',
      creator: 'Playwright',
      organization: 'BCLC',
      vertical: 'Cage Solutions',
    })

    await page.getByRole('button', { name: 'Edit' }).click()
    await page.getByLabel('Confluence destination URL').fill(confluenceDestination!)
    await page.getByRole('button', { name: 'Save changes' }).click()

    await page.getByRole('tab', { name: 'Source Materials' }).click()
    await page.getByRole('button', { name: 'New' }).click()
    await page.getByLabel('Title').fill('PRD live source notes')
    const fixturePath = path.resolve(__dirname, 'fixtures/source-notes.txt')
    await page.locator('input[type="file"]').last().setInputFiles(fixturePath)
    await page.getByRole('button', { name: 'Save' }).click()

    await page.getByRole('tab', { name: 'Outputs' }).click()
    const prdCard = page.locator('.session-card').filter({ has: page.getByText('PRD draft') }).first()

    await prdCard.getByRole('button', { name: 'Update artifact' }).click()
    await expect(prdCard.getByText(/Last generated/i)).toBeVisible({ timeout: 90_000 })

    await prdCard.getByRole('button', { name: 'Publish' }).click()
    await expect(page.getByText(/Published to Confluence page/i)).toBeVisible({ timeout: 90_000 })
    await expect(prdCard.getByRole('link', { name: /Open linked Confluence page|Open Confluence destination/i })).toBeVisible()
  })
})
