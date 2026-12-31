import { expect, test } from '@playwright/test'

const NOTICE =
  'NOTIFICATION REGARDING SCHOLARSHIP SCHEME\n\n' +
  'Applicants shall furnish the requisite documentation through the designated digital ' +
  'portal within the stipulated period, notwithstanding any prior communications ' +
  'hereinabove referenced. Failure to comply with the aforementioned stipulations shall ' +
  'result in disqualification of the application without further recourse.\n\n' +
  'Submit all documents prior to 15 August 2026. Call 1800-000-2222 for help.'

const CORE_PAGES = ['/', '/analyze', '/history', '/about', '/responsible-ai']

const VIEWPORTS = [
  { name: 'mobile', width: 375, height: 667 },
  { name: 'tablet', width: 768, height: 1024 },
  { name: 'desktop', width: 1440, height: 900 },
]

async function expectVisibleFocus(locator) {
  await expect(locator).toBeFocused()
  const styles = await locator.evaluate((element) => {
    const style = getComputedStyle(element)
    return {
      outlineStyle: style.outlineStyle,
      outlineWidth: style.outlineWidth,
      boxShadow: style.boxShadow,
    }
  })
  const outlineWidth = Number.parseFloat(styles.outlineWidth) || 0
  const hasOutline =
    styles.outlineStyle !== 'none' &&
    styles.outlineStyle !== 'hidden' &&
    outlineWidth >= 2
  expect(hasOutline || styles.boxShadow !== 'none').toBe(true)
}

async function expectNoHorizontalOverflow(page) {
  const metrics = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
  }))
  expect(metrics.scrollWidth).toBeLessThanOrEqual(metrics.innerWidth + 1)
}

async function collectContrastFailures(page) {
  return page.evaluate(() => {
    function parseColor(value) {
      const match = String(value).match(/rgba?\(([^)]+)\)/)
      if (!match) return null
      const parts = match[1].split(',').map((part) => Number.parseFloat(part.trim()))
      return {
        r: parts[0],
        g: parts[1],
        b: parts[2],
        a: parts.length > 3 ? parts[3] : 1,
      }
    }

    function composite(foreground, background) {
      return {
        r: foreground.r * foreground.a + background.r * (1 - foreground.a),
        g: foreground.g * foreground.a + background.g * (1 - foreground.a),
        b: foreground.b * foreground.a + background.b * (1 - foreground.a),
        a: 1,
      }
    }

    function relativeLuminance(color) {
      const channels = [color.r, color.g, color.b].map((value) => {
        const normalized = value / 255
        return normalized <= 0.03928
          ? normalized / 12.92
          : ((normalized + 0.055) / 1.055) ** 2.4
      })
      return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
    }

    function contrastRatio(foreground, background) {
      const first = relativeLuminance(foreground)
      const second = relativeLuminance(background)
      const lighter = Math.max(first, second)
      const darker = Math.min(first, second)
      return (lighter + 0.05) / (darker + 0.05)
    }

    function effectiveBackground(element) {
      const layers = []
      let node = element
      while (node && node.nodeType === 1) {
        const background = parseColor(getComputedStyle(node).backgroundColor)
        if (background && background.a > 0) {
          layers.push(background)
          if (background.a >= 0.999) break
        }
        node = node.parentElement
      }
      let base = { r: 255, g: 255, b: 255, a: 1 }
      for (let index = layers.length - 1; index >= 0; index -= 1) {
        base = composite(layers[index], base)
      }
      return base
    }

    function effectiveOpacity(element) {
      let opacity = 1
      let node = element
      while (node && node.nodeType === 1) {
        const value = Number.parseFloat(getComputedStyle(node).opacity)
        if (Number.isFinite(value)) opacity *= value
        node = node.parentElement
      }
      return opacity
    }

    const selector =
      'h1,h2,h3,h4,h5,h6,p,a,button,label,dt,dd,li,span,code,strong'
    const failures = []
    for (const element of document.querySelectorAll(selector)) {
      if (element.closest('[aria-hidden="true"]')) continue
      if (element.closest('[disabled], [aria-disabled="true"]')) continue
      if (element.closest('.sr-only')) continue
      const text = (element.innerText || '').trim()
      if (!text) continue
      const rect = element.getBoundingClientRect()
      if (rect.width <= 2 || rect.height <= 2) continue
      const style = getComputedStyle(element)
      if (
        style.display === 'none' ||
        style.visibility === 'hidden' ||
        effectiveOpacity(element) < 0.99
      ) {
        continue
      }
      const foreground = parseColor(style.color)
      if (!foreground) continue
      const background = effectiveBackground(element)
      const resolvedForeground =
        foreground.a < 0.999 ? composite(foreground, background) : foreground
      const ratio = contrastRatio(resolvedForeground, background)
      const fontSize = Number.parseFloat(style.fontSize) || 16
      const fontWeight = Number.parseInt(style.fontWeight, 10) || 400
      const isLarge = fontSize >= 24 || (fontSize >= 18.66 && fontWeight >= 700)
      const required = isLarge ? 3 : 4.5
      if (ratio + 0.01 < required) {
        failures.push({
          tag: element.tagName.toLowerCase(),
          className: String(element.className).slice(0, 90),
          text: text.slice(0, 50),
          ratio: Number(ratio.toFixed(2)),
          required,
        })
      }
    }
    return failures
  })
}

test('semantic landmarks, headings, skip link and accessible names', async ({ page }) => {
  for (const path of CORE_PAGES) {
    await page.goto(path)
    await expect(page.locator('h1')).toBeVisible()

    const audit = await page.evaluate(() => {
      const headings = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(
        (heading) => Number(heading.tagName.slice(1)),
      )
      const headingSkips = []
      for (let index = 1; index < headings.length; index += 1) {
        if (headings[index] > headings[index - 1] + 1) {
          headingSkips.push(`${headings[index - 1]}->${headings[index]}`)
        }
      }
      const visible = (element) => {
        const rect = element.getBoundingClientRect()
        const style = getComputedStyle(element)
        return (
          rect.width > 0 &&
          rect.height > 0 &&
          style.display !== 'none' &&
          style.visibility !== 'hidden'
        )
      }
      const accessibleName = (element) => {
        const ariaLabel = element.getAttribute('aria-label')
        if (ariaLabel && ariaLabel.trim()) return ariaLabel.trim()
        const labelledBy = element.getAttribute('aria-labelledby')
        if (labelledBy) {
          const text = labelledBy
            .split(/\s+/)
            .map((id) => document.getElementById(id)?.textContent || '')
            .join(' ')
            .trim()
          if (text) return text
        }
        if (
          element.tagName === 'INPUT' ||
          element.tagName === 'TEXTAREA' ||
          element.tagName === 'SELECT'
        ) {
          if (element.labels && element.labels.length > 0) {
            const text = [...element.labels]
              .map((label) => label.textContent || '')
              .join(' ')
              .trim()
            if (text) return text
          }
        }
        return (
          element.getAttribute('title')?.trim() ||
          element.textContent?.trim() ||
          ''
        )
      }
      const unnamedControls = [
        ...document.querySelectorAll(
          'a[href], button, input:not([type="hidden"]), textarea, select',
        ),
      ]
        .filter(visible)
        .filter((element) => !accessibleName(element))
        .map((element) => element.tagName.toLowerCase())
      return {
        h1Count: document.querySelectorAll('h1').length,
        headingSkips,
        hasHeader: Boolean(document.querySelector('header')),
        hasNav: Boolean(document.querySelector('nav[aria-label]')),
        hasMain: Boolean(document.querySelector('main')),
        hasFooter: Boolean(document.querySelector('footer')),
        unnamedControls,
        positiveTabIndex: [
          ...document.querySelectorAll('[tabindex]'),
        ].filter((element) => Number(element.getAttribute('tabindex')) > 0).length,
      }
    })

    expect(audit.h1Count).toBe(1)
    expect(audit.headingSkips).toEqual([])
    expect(audit.hasHeader).toBe(true)
    expect(audit.hasNav).toBe(true)
    expect(audit.hasMain).toBe(true)
    expect(audit.hasFooter).toBe(true)
    expect(audit.unnamedControls).toEqual([])
    expect(audit.positiveTabIndex).toBe(0)
  }

  // Skip link must be reachable first from the keyboard and become visible on focus.
  await page.goto('/')
  await page.evaluate(() => {
    if (document.activeElement instanceof HTMLElement) {
      document.activeElement.blur()
    }
  })
  await page.keyboard.press('Tab')
  const skipLink = page.getByRole('link', { name: 'Skip to main content' })
  await expect(skipLink).toBeFocused()
  const box = await skipLink.boundingBox()
  expect(box && box.width > 20 && box.height > 10).toBe(true)
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/#main-content$/)
})

test('keyboard-only error handling, analyze flow, focus visibility and improvement', async ({
  page,
}) => {
  await page.goto('/analyze')
  const textarea = page.getByLabel('Document text')
  await textarea.focus()
  await expectVisibleFocus(textarea)

  // Short input triggers a server-side validation error announced as an alert.
  await page.keyboard.type('Too short')
  await page.keyboard.press('Tab')
  await expectVisibleFocus(page.getByRole('button', { name: 'Complicated notice' }))
  await page.keyboard.press('Tab')
  await expectVisibleFocus(page.getByRole('button', { name: 'Simple notice' }))
  await page.keyboard.press('Tab')
  const submit = page.getByRole('button', { name: 'Analyze Document' })
  await expectVisibleFocus(submit)
  await page.keyboard.press('Enter')
  await expect(page.getByRole('alert')).toContainText(/enough text/i)

  // Replace with a valid notice using keyboard input and submit.
  await textarea.focus()
  await page.keyboard.press('Control+A')
  await page.keyboard.type(NOTICE)
  await page.keyboard.press('Tab')
  await page.keyboard.press('Tab')
  await page.keyboard.press('Tab')
  await expectVisibleFocus(submit)
  await page.keyboard.press('Enter')
  await page.waitForURL(/\/report\/[0-9a-f-]{36}$/)

  const reportHeading = page.getByRole('heading', {
    name: 'Accessibility Audit Report',
  })
  await expect(reportHeading).toBeVisible()
  await expect(reportHeading).toBeFocused()

  // From the focused report heading, Tab reaches the first improvement action.
  await page.keyboard.press('Tab')
  const firstFinding = page.locator('article[aria-labelledby]').first()
  const improveButton = firstFinding.getByRole('button', {
    name: /Suggest improvement|Request another suggestion/,
  })
  await expectVisibleFocus(improveButton)
  await expect(improveButton).toHaveAttribute('aria-expanded', 'false')
  await page.keyboard.press('Enter')
  await expect(
    firstFinding.getByText('Suggested revision — human review required'),
  ).toBeVisible()
  await expect(improveButton).toHaveAttribute('aria-expanded', 'true')
})

test('automated color contrast checks on core pages and report', async ({ page }) => {
  for (const path of CORE_PAGES) {
    await page.goto(path)
    await expect(page.locator('h1')).toBeVisible()
    const failures = await collectContrastFailures(page)
    expect(failures, `contrast failures on ${path}`).toEqual([])
  }

  await page.goto('/analyze')
  await page.getByLabel('Document text').fill(NOTICE)
  await page.getByRole('button', { name: 'Analyze Document' }).click()
  await page.waitForURL(/\/report\/[0-9a-f-]{36}$/)
  await expect(
    page.getByRole('heading', { name: 'Accessibility Audit Report' }),
  ).toBeVisible()
  const reportFailures = await collectContrastFailures(page)
  expect(reportFailures, 'contrast failures on report').toEqual([])
})

test('responsive layouts have no horizontal overflow on mobile, tablet and desktop', async ({
  page,
}) => {
  await page.goto('/analyze')
  await page.getByLabel('Document text').fill(NOTICE)
  await page.getByRole('button', { name: 'Analyze Document' }).click()
  await page.waitForURL(/\/report\/[0-9a-f-]{36}$/)
  const reportUrl = page.url()
  await expect(
    page.getByRole('heading', { name: 'Accessibility Audit Report' }),
  ).toBeVisible()

  for (const viewport of VIEWPORTS) {
    await page.setViewportSize({ width: viewport.width, height: viewport.height })
    for (const path of [...CORE_PAGES, reportUrl]) {
      await page.goto(path)
      await expect(page.locator('h1')).toBeVisible()
      await expectNoHorizontalOverflow(page)
      const navLinks = page.getByRole('navigation', {
        name: 'Primary navigation',
      })
      await expect(navLinks).toBeVisible()
      const clipped = await navLinks.evaluate((nav) =>
        [...nav.querySelectorAll('a')].filter((link) => {
          const rect = link.getBoundingClientRect()
          return (
            rect.width <= 0 ||
            rect.right > window.innerWidth + 1 ||
            rect.left < -1
          )
        }).length,
      )
      expect(clipped, `${viewport.name} clipped nav links on ${path}`).toBe(0)
    }
  }
})

test('report announcements expose score, coverage and delete-dialog semantics', async ({
  page,
}) => {
  await page.goto('/analyze')
  await page.getByLabel('Document text').fill(NOTICE)
  await page.getByRole('button', { name: 'Analyze Document' }).click()
  await page.waitForURL(/\/report\/[0-9a-f-]{36}$/)

  const gauge = page.getByRole('img', { name: /Accessibility score:/ })
  await expect(gauge).toBeVisible()
  const progress = page.getByRole('progressbar', { name: 'Assessment coverage' })
  await expect(progress).toHaveAttribute('aria-valuenow', /\d+/)
  await expect(progress).toHaveAttribute('aria-valuetext', /of registered checks/)

  await page.getByRole('button', { name: 'Delete report' }).click()
  const dialog = page.getByRole('alertdialog', { name: 'Delete this report?' })
  await expect(dialog).toBeVisible()
  const describedBy = await dialog.getAttribute('aria-describedby')
  expect(describedBy).toBeTruthy()
  await expect(dialog.locator(`#${describedBy}`)).toContainText(
    'cannot be undone',
  )
  // Keyboard can reach the confirmation actions and cancel without deleting.
  await page.keyboard.press('Tab')
  await expect(
    page.getByRole('button', { name: 'Yes, delete report' }),
  ).toBeFocused()
  await page.keyboard.press('Tab')
  await expect(page.getByRole('button', { name: 'Cancel' })).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(dialog).toBeHidden()
})
