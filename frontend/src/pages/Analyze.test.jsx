import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import Analyze from './Analyze'
import { AnalysisProvider } from '../context/AnalysisContext'
import { loadHistory } from '../utils/reportStore'
import { analyzeText } from '../api/client'

vi.mock('../api/client', async (importOriginal) => {
  const actual = await importOriginal()
  return {
    ...actual,
    analyzeText: vi.fn(),
    analyzeFile: vi.fn(),
  }
})

function renderAnalyze() {
  return render(
    <AnalysisProvider>
      <MemoryRouter initialEntries={['/analyze']}>
        <Routes>
          <Route path="/analyze" element={<Analyze />} />
          <Route path="/report/:analysisId" element={<div>Report destination</div>} />
        </Routes>
      </MemoryRouter>
    </AnalysisProvider>,
  )
}

describe('Analyze page', () => {
  beforeEach(() => {
    analyzeText.mockReset()
  })

  it('analyzes pasted text, stores the capability token and navigates to the report URL', async () => {
    analyzeText.mockResolvedValue({
      analysis_id: 'new-analysis',
      capability_token: 'new-token',
      filename: null,
      input_type: 'text',
      created_at: '2026-12-31T10:00:00.000Z',
      expires_at: '2027-01-01T10:00:00.000Z',
      score: 88,
      score_label: 'Good Accessibility',
      coverage_percent: 100,
      coverage_status: 'complete',
      actual_provider: 'deterministic',
      requested_provider: 'mock',
      fallback_flag: false,
      summary: 'Summary',
    })
    const user = userEvent.setup()
    renderAnalyze()

    await user.type(screen.getByLabelText('Document text'), 'Library closed on Monday.')
    await user.click(screen.getByRole('button', { name: 'Analyze Document' }))

    await waitFor(() =>
      expect(analyzeText).toHaveBeenCalledWith('Library closed on Monday.'),
    )
    expect(await screen.findByText('Report destination')).toBeInTheDocument()
    const history = loadHistory()
    expect(history).toHaveLength(1)
    expect(history[0].analysis_id).toBe('new-analysis')
    expect(history[0].capability_token).toBe('new-token')
  })

  it('shows an error and does not navigate if no capability token is returned', async () => {
    analyzeText.mockResolvedValue({ analysis_id: 'new-analysis' })
    const user = userEvent.setup()
    renderAnalyze()

    await user.type(screen.getByLabelText('Document text'), 'Some text')
    await user.click(screen.getByRole('button', { name: 'Analyze Document' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(/access key was returned/)
    expect(screen.queryByText('Report destination')).not.toBeInTheDocument()
    expect(loadHistory()).toEqual([])
  })

  it('rejects non-PDF files on the client', async () => {
    const user = userEvent.setup({ applyAccept: false })
    renderAnalyze()

    await user.click(screen.getByRole('button', { name: 'Upload PDF' }))
    const input = document.getElementById('pdf-upload')
    const file = new File(['hello'], 'notes.txt', { type: 'text/plain' })
    await user.upload(input, file)

    expect(await screen.findByRole('alert')).toHaveTextContent(/Only PDF files/)
  })
})
