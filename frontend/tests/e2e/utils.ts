import { expect, type Page } from '@playwright/test'

export async function createProject(page: Page, options?: {
  name?: string
  summary?: string
  projectType?: 'full_discovery' | 'change_request_discovery'
  creator?: string
  plan?: string
  confluenceDestination?: string
  organization?: string
  vertical?: string
}) {
  const name = options?.name ?? `PW Project ${Date.now()}`
  const summary = options?.summary ?? 'Playwright project summary'

  await page.goto('/')
  const createProjectButton = page.getByRole('button', { name: 'Create new project' })
  await expect(createProjectButton).toBeVisible()
  await createProjectButton.click()
  await expect(page.getByLabel('Project name')).toBeVisible()

  if (options?.projectType === 'change_request_discovery') {
    await page.getByLabel('Project type').click()
    await page.getByRole('option', { name: /Change Request Discovery/i }).click()
  }

  await page.getByLabel('Project name').fill(name)
  await page.getByLabel('Summary').fill(summary)
  if (options?.creator) {
    await page.getByLabel('Creator').fill(options.creator)
  }
  if (options?.plan) {
    await page.getByLabel(options?.projectType === 'change_request_discovery' ? 'PLAN' : 'Plan ID or URL').fill(options.plan)
  }
  if (options?.confluenceDestination) {
    await page.getByLabel('Confluence destination URL').fill(options.confluenceDestination)
  }
  if (options?.organization) {
    await page.getByLabel('Organizations').click()
    await page.getByRole('option', { name: options.organization }).click()
    await page.keyboard.press('Escape')
  }
  if (options?.vertical) {
    await page.getByLabel('Vertical').click()
    await page.getByRole('option', { name: options.vertical }).click()
  }
  await page.getByRole('button', { name: /Create project/i }).click()
  await expect(page.getByRole('heading', { name })).toBeVisible()

  return { name, summary }
}
