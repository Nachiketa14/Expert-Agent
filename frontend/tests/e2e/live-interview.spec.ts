import { expect, test } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { createProject } from './utils'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const runLiveAi = process.env.PLAYWRIGHT_LIVE_AI === '1'

test.describe('Live interview', () => {
  test.skip(!runLiveAi, 'Set PLAYWRIGHT_LIVE_AI=1 to run live interview coverage.')

  test('can run a real SME-style interview turn', async ({ page }) => {
    test.setTimeout(120_000)

    await createProject(page, {
      name: `PW Live Interview ${Date.now()}`,
      summary: 'Live interview integration test project.',
      creator: 'Playwright',
      organization: 'BCLC',
      vertical: 'Cage Solutions',
    })

    await page.getByRole('tab', { name: 'Source Materials' }).click()
    await page.getByRole('button', { name: 'New' }).click()
    await page.getByLabel('Title').fill('Live interview notes')

    const fixturePath = path.resolve(__dirname, 'fixtures/source-notes.txt')
    await page.locator('input[type="file"]').last().setInputFiles(fixturePath)
    await page.getByRole('button', { name: 'Save' }).click()
    await expect(page.getByRole('button', { name: /Live interview notes/i })).toBeVisible()

    await page.getByRole('tab', { name: 'Sessions' }).click()
    await page.getByRole('button', { name: 'New' }).click()
    await page.getByLabel('Session title').fill('Live SME interview')
    await page.getByLabel('Topic').fill('junket operating model')
    await page.getByRole('button', { name: 'Add session' }).click()

    await page.getByRole('button', { name: 'Start Interview' }).click()
    await expect(page.locator('.session-message--assistant').last()).toBeVisible({ timeout: 60_000 })

    await page.getByLabel('Respond as the SME').fill('The cage and table teams need junket-specific controls embedded in the existing workflows.')
    await page.getByRole('button', { name: 'Send', exact: true }).click()
    await expect(page.locator('.session-message--assistant')).toHaveCount(2, { timeout: 60_000 })
  })
})
