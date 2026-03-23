import { expect, test } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const runLiveAi = process.env.PLAYWRIGHT_LIVE_AI === '1'

test.describe('Expert Agent smoke flow', () => {
  test('can create a project, upload source material, create a session, and start an interview', async ({ page, request }) => {
    await page.goto('/')

    await page.getByRole('button', { name: 'Create new project' }).click()

    const projectName = `PW Smoke ${Date.now()}`
    await page.getByLabel('Project name').fill(projectName)
    await page.getByLabel('Summary').fill('Playwright smoke test project for PM workflow validation.')
    await page.getByRole('button', { name: 'Create project' }).click()

    await expect(page.getByRole('heading', { name: projectName })).toBeVisible()

    await page.getByRole('tab', { name: 'Source Materials' }).click()
    await page.getByRole('button', { name: 'New' }).click()
    await page.getByLabel('Title').fill('Smoke source notes')

    const fixturePath = path.resolve(__dirname, 'fixtures/source-notes.txt')
    await page.locator('input[type="file"]').last().setInputFiles(fixturePath)
    await expect(page.getByLabel('Content')).toContainText('Junket workflow discovery notes')
    await page.getByRole('button', { name: 'Save' }).click()
    await expect(page.getByRole('button', { name: /Smoke source notes/i })).toBeVisible()

    await page.getByRole('tab', { name: 'Sessions' }).click()
    await page.getByRole('button', { name: 'New' }).click()
    await page.getByLabel('Session title').fill('Smoke interview session')
    await page.getByLabel('Topic').fill('junket workflows')
    await page.getByRole('button', { name: 'Add session' }).click()

    await expect(page.getByRole('heading', { name: 'Smoke interview session' })).toBeVisible()

    const configResponse = await request.get('/api/config')
    const config = await configResponse.json()
    if (runLiveAi && config.runtime?.server_credentials?.openai) {
      await page.getByRole('button', { name: 'Start Interview' }).click()
      await expect(page.locator('.session-message--assistant').last()).toBeVisible()

      await page.getByLabel('Respond as the SME').fill('We need junket-aware workflows embedded in the existing cage and table tools.')
      await page.getByRole('button', { name: 'Send' }).click()
      await expect(page.locator('.session-message--assistant')).toHaveCount(2)
    } else {
      await expect(page.getByRole('button', { name: 'Start Interview' })).toBeVisible()
    }
  })
})
