import { expect, test } from '@playwright/test'
import { readFile } from 'node:fs/promises'

const NOTICE =
  'NOTIFICATION REGARDING SCHOLARSHIP SCHEME\n\n' +
  'Applicants shall furnish the requisite documentation through the designated digital ' +
  'portal within the stipulated period, notwithstanding any prior communications ' +
  'hereinabove referenced. Failure to comply with the aforementioned stipulations shall ' +
  'result in disqualification of the application without further recourse.\n\n' +
  'Submit all documents prior to 15 August 2026. Call 1800-000-2222 for help.'

test('analyze, refresh, improve, export, list and delete a report', async ({ page }) => {
  const consoleMessages = []
  const requestUrls = []
  const analysisResponsePromises = []
  page.on('console', (message) => consoleMessages.push(message.text()))
  page.on('pageerror', (error) => consoleMessages.push(String(error)))
  page.on('request', (request) => requestUrls.push(request.url()))
  page.on('response', (response) => {
    if (
      response.request().method() === 'GET' &&
      /\/api\/analysis\/[^/]+$/.test(response.url())
    ) {
      analysisResponsePromises.push(response.text().catch(() => ''))
    }
  })

  await page.goto('/analyze')
  await page.getByLabel('Document text').fill(NOTICE)
  await page.getByRole('button', { name: 'Analyze Document' }).click()

  await page.waitForURL(/\/report\/[0-9a-f-]{36}$/)
  const reportUrl = page.url()
  expect(reportUrl).not.toContain('token')
  const analysisId = reportUrl.split('/').pop()

  await expect(
    page.getByRole('heading', { name: 'Accessibility Audit Report' }),
  ).toBeVisible()
  await expect(page.getByText('Deterministic checks (offline)').first()).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Assessment coverage' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Barriers found' })).toBeVisible()

  // Refresh-safe URL: a full reload must re-fetch the report from the API
  // using the capability token kept in localStorage.
  await page.reload()
  await expect(
    page.getByRole('heading', { name: 'Accessibility Audit Report' }),
  ).toBeVisible()
  await expect(page.getByText('Analysis ID')).toBeVisible()
  expect(page.url()).toBe(reportUrl)

  // Improvement assistant on the first barrier.
  const improveButtons = page.getByRole('button', { name: 'Suggest improvement' })
  await expect(improveButtons.first()).toBeVisible()
  await improveButtons.first().click()
  await expect(
    page.getByText('Suggested revision — human review required'),
  ).toBeVisible()
  await expect(page.getByText(/Fact-preservation check/)).toBeVisible()

  // JSON export is downloadable and must not contain the capability token.
  const stored = await page.evaluate(() =>
    JSON.parse(localStorage.getItem('samanta.reportHistory.v1') || '[]'),
  )
  expect(stored).toHaveLength(1)
  expect(stored[0].capability_token).toBeTruthy()
  const token = stored[0].capability_token
  expect(page.url()).not.toContain(token)

  // The access token lives only in the dedicated localStorage history entry.
  // It must never appear in the DOM, console, request URLs, or API responses.
  expect(await page.evaluate(() => Object.keys(localStorage))).toEqual([
    'samanta.reportHistory.v1',
  ])
  expect(await page.evaluate(() => Object.keys(sessionStorage))).toEqual([])
  expect(await page.content()).not.toContain(token)
  expect(consoleMessages.join('\n')).not.toContain(token)
  expect(requestUrls.filter((url) => url.includes(token))).toEqual([])
  expect(requestUrls.filter((url) => /gsk_|GROQ_API_KEY/.test(url))).toEqual([])
  const analysisBodies = await Promise.all(analysisResponsePromises)
  expect(analysisBodies.length).toBeGreaterThan(0)
  for (const body of analysisBodies) {
    expect(body).not.toContain(token)
    expect(JSON.parse(body).capability_token).toBeNull()
  }

  const downloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Export JSON' }).click()
  const download = await downloadPromise
  const filePath = await download.path()
  const exported = await readFile(filePath, 'utf8')
  expect(exported).toContain('"export_schema": "samanta-report-v1"')
  expect(exported).not.toContain(token)

  // HTML export must be escaped and must not embed the capability token.
  const htmlDownloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Export HTML' }).click()
  const htmlDownload = await htmlDownloadPromise
  const htmlExport = await readFile(await htmlDownload.path(), 'utf8')
  expect(htmlExport).toContain('Accessibility Gap Audit Report')
  expect(htmlExport).not.toContain(token)

  // Saved reports list links to the same report.
  await page.getByRole('link', { name: 'Saved reports', exact: true }).click()
  await page.waitForURL(/\/history$/)
  await expect(page.getByRole('heading', { name: 'Saved reports' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Pasted text' })).toBeVisible()
  await page.getByRole('link', { name: 'Pasted text' }).click()
  await page.waitForURL(new RegExp(`/report/${analysisId}$`))
  await expect(
    page.getByRole('heading', { name: 'Accessibility Audit Report' }),
  ).toBeVisible()

  // Delete removes the report from the server and local history.
  await page.getByRole('button', { name: 'Delete report' }).click()
  await page.getByRole('button', { name: 'Yes, delete report' }).click()
  await page.waitForURL(/\/analyze$/)
  await expect(page.getByText('Report deleted from the server')).toBeVisible()
  const remaining = await page.evaluate(() =>
    JSON.parse(localStorage.getItem('samanta.reportHistory.v1') || '[]'),
  )
  expect(remaining).toEqual([])
})

test('direct report link without a saved access key stays unavailable', async ({ page }) => {
  await page.goto('/report/00000000-0000-0000-0000-000000000000')
  await expect(
    page.getByRole('heading', { name: 'Report not available' }),
  ).toBeVisible()
  await expect(page.getByRole('alert')).toContainText(/isn't available in this browser/)
})

test('legacy /results redirects to the latest report or the analyze page', async ({ page }) => {
  await page.goto('/results')
  await page.waitForURL(/\/analyze$/)
  await expect(page.getByRole('heading', { name: 'Analyze a Document' })).toBeVisible()
})

test('unsupported upload is rejected with an accessible message', async ({ page }) => {
  await page.goto('/analyze')
  await page.getByRole('button', { name: 'Upload PDF' }).click()
  await page.locator('#pdf-upload').setInputFiles({
    name: 'notes.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('this is not a pdf'),
  })
  await expect(page.getByRole('alert')).toContainText('Only PDF files are supported')
  await expect(page.getByRole('button', { name: 'Analyze Document' })).toBeDisabled()
})
