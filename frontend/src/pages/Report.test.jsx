import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import Report from './Report'
import { AnalysisProvider } from '../context/AnalysisContext'
import { addHistoryEntry, loadHistory } from '../utils/reportStore'
import { deleteAnalysis, getAnalysis } from '../api/client'

vi.mock('../api/client', async (importOriginal) => {
  const actual = await importOriginal()
  return {
    ...actual,
    getAnalysis: vi.fn(),
    deleteAnalysis: vi.fn(),
  }
})

function makeReport(overrides = {}) {
  return {
    analysis_id: 'a1',
    capability_token: 'token-a1',
    filename: 'scholarship.pdf',
    input_type: 'pdf',
    created_at: '2026-12-31T10:00:00.000Z',
    expires_at: '2027-01-01T10:00:00.000Z',
    summary: 'A scholarship notice.',
    score: null,
    score_label: null,
    overall_reasoning: 'Coverage is too low to issue a numeric score.',
    requested_provider: 'groq',
    actual_provider: 'deterministic',
    fallback_flag: true,
    fallback_reason: 'missing_credentials',
    analysis_status: 'completed_with_fallback',
    model_name: 'deterministic-v1',
    provider_latency_ms: 12,
    coverage_percent: 58.3,
    coverage_status: 'limited',
    assessed_checks: 7,
    total_checks: 12,
    checks: [
      {
        check_id: 'language_clarity',
        label: 'Language clarity',
        category: 'language_accessibility',
        status: 'observed',
        outcome: 'barrier',
        detail: 'Formal wording detected',
      },
      {
        check_id: 'digital_accessibility_indicators',
        label: 'Digital accessibility indicators',
        category: 'digital_accessibility',
        status: 'unavailable',
        outcome: 'unavailable',
        detail: 'Short document',
      },
    ],
    barriers: [
      {
        finding_id: 'f1',
        check_id: 'language_clarity',
        category: 'language_accessibility',
        title: 'Formal wording',
        description: 'The notice uses formal words.',
        severity: 'medium',
        assessment_status: 'observed',
        evidence_strength: 'strong',
        detection_method: 'deterministic_rule',
        evidence: 'shall furnish',
        recommendation: 'Use everyday words.',
        guideline_references: [
          {
            key: 'gl-002',
            title: 'Avoid unexplained jargon and legal phrasing',
            version: 1,
            guidance_type: 'samanta_guidance',
          },
        ],
      },
    ],
    missing_information: ['A clear deadline'],
    simplification_suggestions: [],
    extracted_text_preview: 'Applicants shall furnish documents.',
    ...overrides,
  }
}

function renderReportRoute(initialPath = '/report/a1') {
  return render(
    <AnalysisProvider>
      <MemoryRouter initialEntries={[initialPath]}>
        <Routes>
          <Route path="/report/:analysisId" element={<Report />} />
          <Route path="/analyze" element={<div>Analyze landing</div>} />
          <Route path="/history" element={<div>History page</div>} />
        </Routes>
      </MemoryRouter>
    </AnalysisProvider>,
  )
}

describe('Report page', () => {
  beforeEach(() => {
    getAnalysis.mockReset()
    deleteAnalysis.mockReset()
  })

  it('reloads a saved report from the API using the stored capability token', async () => {
    addHistoryEntry(makeReport())
    const fetched = makeReport()
    getAnalysis.mockResolvedValue(fetched)

    renderReportRoute()

    expect(await screen.findByRole('heading', { name: 'Accessibility Audit Report' })).toBeInTheDocument()
    expect(getAnalysis).toHaveBeenCalledWith('a1', 'token-a1')
    expect(screen.getByText('Limited assessment')).toBeInTheDocument()
    expect(screen.getByText(/Deterministic fallback was used/)).toBeInTheDocument()
    expect(screen.getAllByText(/7 of 12 registered checks/).length).toBeGreaterThan(0)
    expect(screen.getByRole('heading', { name: 'Formal wording' })).toBeInTheDocument()
    expect(screen.getByText('Avoid unexplained jargon and legal phrasing')).toBeInTheDocument()
    expect(screen.getByText('A clear deadline')).toBeInTheDocument()
  })

  it('explains when a report is unavailable without a local access key', () => {
    renderReportRoute()

    expect(
      screen.getByRole('heading', { name: 'Report not available' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent(
      /isn't available in this browser/,
    )
    expect(getAnalysis).not.toHaveBeenCalled()
  })

  it('handles an expired or deleted report from the API', async () => {
    addHistoryEntry(makeReport())
    getAnalysis.mockRejectedValue(
      Object.assign(new Error('Report not found'), { name: 'ApiError', status: 404 }),
    )
    const { ApiError } = await import('../api/client')
    getAnalysis.mockRejectedValue(new ApiError('Report not found', 404))

    renderReportRoute()

    expect(
      await screen.findByRole('heading', { name: 'Report not available' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent(
      /was not found, has expired/,
    )
  })

  it('deletes the report and clears local history', async () => {
    addHistoryEntry(makeReport())
    getAnalysis.mockResolvedValue(makeReport())
    deleteAnalysis.mockResolvedValue({ status: 'deleted' })
    const user = userEvent.setup()

    renderReportRoute()
    await screen.findByRole('heading', { name: 'Accessibility Audit Report' })

    await user.click(screen.getByRole('button', { name: 'Delete report' }))
    await user.click(screen.getByRole('button', { name: 'Yes, delete report' }))

    await waitFor(() => expect(deleteAnalysis).toHaveBeenCalledWith('a1', 'token-a1'))
    expect(await screen.findByText('Analyze landing')).toBeInTheDocument()
    expect(loadHistory()).toEqual([])
  })

  it('offers export actions', async () => {
    addHistoryEntry(makeReport())
    getAnalysis.mockResolvedValue(makeReport())
    renderReportRoute()
    await screen.findByRole('heading', { name: 'Accessibility Audit Report' })

    expect(screen.getByRole('button', { name: 'Export HTML' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Export JSON' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Print' })).toBeInTheDocument()
  })
})
