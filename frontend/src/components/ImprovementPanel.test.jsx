import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import ImprovementPanel from './ImprovementPanel'
import { improveAnalysis } from '../api/client'

vi.mock('../api/client', () => ({
  improveAnalysis: vi.fn(),
}))

const suggestion = {
  finding_id: 'f1',
  original_text: 'Applicants shall furnish documents prior to 15 August 2026.',
  improved_text: 'Applicants must submit documents before 15 August 2026.',
  changes: ['Replaced "shall furnish" with "must submit"'],
  preserved_facts: ['15 August 2026'],
  fact_preservation_verified: true,
  requires_human_review: true,
  message: 'Check that the revised excerpt still says what you intend.',
}

describe('ImprovementPanel', () => {
  beforeEach(() => {
    improveAnalysis.mockReset()
  })

  it('requests and displays a suggestion with human review notice', async () => {
    improveAnalysis.mockResolvedValue(suggestion)
    const user = userEvent.setup()
    render(<ImprovementPanel analysisId="a1" token="tok" findingId="f1" />)

    await user.click(screen.getByRole('button', { name: /Suggest improvement/i }))

    expect(improveAnalysis).toHaveBeenCalledWith('a1', 'tok', 'f1')
    expect(
      await screen.findByText('Suggested revision — human review required'),
    ).toBeInTheDocument()
    expect(screen.getByText(suggestion.improved_text)).toBeInTheDocument()
    expect(screen.getByText(/Fact-preservation check passed/)).toBeInTheDocument()
    expect(screen.getByText(/Human review is required before use/)).toBeInTheDocument()
    expect(screen.getByText('15 August 2026')).toBeInTheDocument()
  })

  it('shows an error message when the request fails', async () => {
    improveAnalysis.mockRejectedValue(new Error('Report expired'))
    const user = userEvent.setup()
    render(<ImprovementPanel analysisId="a1" token="tok" findingId="f1" />)

    await user.click(screen.getByRole('button', { name: /Suggest improvement/i }))

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Report expired')
  })

  it('flags failed fact preservation explicitly', async () => {
    improveAnalysis.mockResolvedValue({
      ...suggestion,
      fact_preservation_verified: false,
      message: 'A date or number could not be matched; review manually.',
    })
    const user = userEvent.setup()
    render(<ImprovementPanel analysisId="a1" token="tok" findingId="f1" />)

    await user.click(screen.getByRole('button', { name: /Suggest improvement/i }))
    await waitFor(() =>
      expect(
        screen.getByText(/Fact-preservation check could not be verified/),
      ).toBeInTheDocument(),
    )
  })
})
