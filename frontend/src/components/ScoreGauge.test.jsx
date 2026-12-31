import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import ScoreGauge from './ScoreGauge'

describe('ScoreGauge', () => {
  it('renders a numeric score with accessible label', () => {
    render(
      <ScoreGauge
        score={72}
        label="Minor Barriers"
        coveragePercent={100}
        coverageStatus="complete"
      />,
    )
    expect(
      screen.getByRole('img', { name: /Accessibility score: 72 out of 100/ }),
    ).toBeInTheDocument()
    expect(screen.getByText('Minor Barriers')).toBeInTheDocument()
    expect(screen.getByText('/ 100')).toBeInTheDocument()
  })

  it('renders Limited assessment without a numeric score when null', () => {
    render(
      <ScoreGauge
        score={null}
        label={null}
        coveragePercent={41.7}
        coverageStatus="limited"
      />,
    )
    expect(
      screen.getByRole('img', { name: /Limited assessment/ }),
    ).toBeInTheDocument()
    expect(screen.getByText('Limited assessment')).toBeInTheDocument()
    expect(screen.getByText(/Coverage 41\.7% — no numeric score issued/)).toBeInTheDocument()
    expect(screen.queryByText('/ 100')).not.toBeInTheDocument()
  })

  it('notes partial coverage when a score is shown below complete coverage', () => {
    render(
      <ScoreGauge
        score={80}
        label="Good Accessibility"
        coveragePercent={83.3}
        coverageStatus="partial"
      />,
    )
    expect(screen.getByText(/Partial coverage: 83\.3% of checks assessed/)).toBeInTheDocument()
  })
})
