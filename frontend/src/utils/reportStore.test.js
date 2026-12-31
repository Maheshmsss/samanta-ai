import { describe, expect, it } from 'vitest'
import {
  addHistoryEntry,
  clearHistory,
  getHistoryEntry,
  loadHistory,
  MAX_HISTORY_ENTRIES,
  removeHistoryEntry,
  updateHistoryMetadata,
} from './reportStore'

function makeReport(overrides = {}) {
  return {
    analysis_id: 'analysis-1',
    capability_token: 'secret-token-1',
    filename: 'notice.pdf',
    input_type: 'pdf',
    created_at: '2026-12-31T10:00:00.000Z',
    expires_at: '2027-01-01T10:00:00.000Z',
    score: 72,
    score_label: 'Minor Barriers',
    actual_provider: 'deterministic',
    requested_provider: 'groq',
    fallback_flag: false,
    coverage_percent: 100,
    coverage_status: 'complete',
    summary: 'A short summary',
    ...overrides,
  }
}

describe('reportStore', () => {
  const now = Date.parse('2026-12-31T11:00:00.000Z')

  it('is empty initially', () => {
    expect(loadHistory(now)).toEqual([])
  })

  it('stores and retrieves a report with its capability token', () => {
    const entry = addHistoryEntry(makeReport(), now)
    expect(entry.analysis_id).toBe('analysis-1')
    const loaded = loadHistory(now)
    expect(loaded).toHaveLength(1)
    expect(loaded[0].capability_token).toBe('secret-token-1')
    expect(getHistoryEntry('analysis-1', now)?.capability_token).toBe('secret-token-1')
  })

  it('ignores reports without a capability token', () => {
    expect(addHistoryEntry(makeReport({ capability_token: null }), now)).toBeNull()
    expect(loadHistory(now)).toEqual([])
  })

  it('replaces an existing entry instead of duplicating it', () => {
    addHistoryEntry(makeReport(), now)
    addHistoryEntry(makeReport({ score: 80, filename: 'updated.pdf' }), now)
    const loaded = loadHistory(now)
    expect(loaded).toHaveLength(1)
    expect(loaded[0].score).toBe(80)
    expect(loaded[0].filename).toBe('updated.pdf')
  })

  it('prunes expired entries', () => {
    addHistoryEntry(makeReport(), now)
    addHistoryEntry(
      makeReport({
        analysis_id: 'expired-1',
        capability_token: 'old-token',
        expires_at: '2026-12-31T10:30:00.000Z',
      }),
      now,
    )
    const loaded = loadHistory(now)
    expect(loaded.map((entry) => entry.analysis_id)).toEqual(['analysis-1'])
  })

  it('sorts newest first and caps stored entries', () => {
    for (let i = 0; i < MAX_HISTORY_ENTRIES + 5; i += 1) {
      addHistoryEntry(
        makeReport({
          analysis_id: `analysis-${i}`,
          capability_token: `token-${i}`,
          created_at: new Date(now - i * 1000).toISOString(),
        }),
        now,
      )
    }
    const loaded = loadHistory(now)
    expect(loaded).toHaveLength(MAX_HISTORY_ENTRIES)
    expect(loaded[0].analysis_id).toBe('analysis-0')
  })

  it('updates display metadata after re-fetching a report', () => {
    addHistoryEntry(makeReport(), now)
    updateHistoryMetadata(
      makeReport({
        capability_token: undefined,
        score: 91,
        summary: 'Fresh summary',
        fallback_flag: true,
      }),
      now,
    )
    const entry = getHistoryEntry('analysis-1', now)
    expect(entry.score).toBe(91)
    expect(entry.summary).toBe('Fresh summary')
    expect(entry.fallback_flag).toBe(true)
    // The stored capability token must be preserved across metadata updates.
    expect(entry.capability_token).toBe('secret-token-1')
  })

  it('removes and clears entries', () => {
    addHistoryEntry(makeReport(), now)
    addHistoryEntry(
      makeReport({
        analysis_id: 'analysis-2',
        capability_token: 'token-2',
        created_at: '2026-12-31T10:30:00.000Z',
      }),
      now,
    )
    removeHistoryEntry('analysis-1')
    expect(loadHistory(now).map((entry) => entry.analysis_id)).toEqual(['analysis-2'])
    clearHistory()
    expect(loadHistory(now)).toEqual([])
  })
})
