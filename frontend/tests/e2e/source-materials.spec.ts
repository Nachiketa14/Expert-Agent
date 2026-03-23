import { expect, test } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { createProject } from './utils'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

test.describe('Source materials', () => {
  test('can add text and uploaded source materials with preview cues', async ({ page }) => {
    await createProject(page, {
      name: `PW Sources ${Date.now()}`,
      summary: 'Project for source material validation.',
    })

    await page.getByRole('tab', { name: 'Source Materials' }).click()

    await page.getByRole('button', { name: 'New' }).click()
    await page.getByLabel('Title').fill('Operator notes')
    await page.getByLabel('Content').fill('Operators need junket-aware workflows and cleaner reporting.')
    await page.getByRole('button', { name: 'Save' }).click()
    await expect(page.getByRole('button', { name: /Operator notes/i })).toBeVisible()

    await page.getByRole('button', { name: 'New' }).click()
    await page.getByLabel('Title').fill('Uploaded smoke notes')
    const fixturePath = path.resolve(__dirname, 'fixtures/source-notes.txt')
    await page.locator('input[type="file"]').last().setInputFiles(fixturePath)
    await page.getByRole('button', { name: 'Save' }).click()

    const uploadedRow = page.getByRole('button', { name: /Uploaded smoke notes/i })
    await expect(uploadedRow).toBeVisible()
    await expect(uploadedRow.getByText('TXT')).toBeVisible()

    await uploadedRow.click()
    await page.getByRole('button', { name: 'Preview' }).click()
    await expect(page.getByText(/Extracted text used for synthesis is hidden|Junket workflow discovery notes/i)).toBeVisible()
    await page.getByLabel('Close preview').click()
  })
})
