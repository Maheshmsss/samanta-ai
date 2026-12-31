import { describe, expect, it } from 'vitest'
import {
  buildReportHtml,
  buildReportJson,
  escapeHtml,
  exportFilename,
} from './exportReport'

const baseReport = {
  analysis_id: '12345678-abcd',
  capability_token: 'must-not-leak',
  filename: 'a<b>notice.pdf',
  input_type: 'pdf',
  created_at: '2026-12-31T10:00:00.000Z',
  expires_at: '2027-01-01T10:00:00.000Z',
  summary: 'Summary <script>alert("x")</script>',
  score: 65,
  score_label: 'Some Barriers',
  overall_reasoning: 'Reasoning & <b>markup</b>',
  requested_provider: 'groq',
  actual_provider: 'deterministic',
  fallback_flag: true,
  fallback_reason: 'missing_credentials',
  analysis_status: 'completed_with_fallback',
  model_name: 'openai/gpt-oss-120b',
  coverage_percent: 100,
  coverage_status: 'complete',
  assessed_checks: 12,
  total_checks: 12,
  barriers: [
    {
      finding_id: 'f1',
      category: 'readability',
      title: 'Hard <to> read',
      description: 'Long sentences "quoted"',
      severity: 'high',
      assessment_status: 'observed',
      evidence_strength: 'strong',
      detection_method: 'deterministic_rule',
      evidence: 'evidence text',
      recommendation: 'recommendation text',
      location: 'paragraph 1',
      guideline_references: [
        {
          key: 'gl-002',
          title: 'Avoid jargon',
          version: 1,
          guidance_type: 'samanta_guidance',
        },
      ],
    },
  ],
  checks: [
    {
      check_id: 'readability_complexity',
      label: 'Readability',
      category: 'readability',
      status: 'observed',
      outcome: 'barrier',
      detail: 'Detail <b>',
    },
    {
      check_id: 'headings',
      label: 'Headings',
      category: 'visual_document_accessibility',
      status: 'unavailable',
      outcome: 'unavailable',
      detail: 'Not assessed for short text',
    },
  ],
  missing_information: ['deadline <missing>'],
  simplification_suggestions: [
    { original: 'Original & text', simplified: 'Simpler text' },
  ],
  extracted_text_preview: 'Preview <img src=x onerror=alert(1)>',
}

describe('escapeHtml', () => {
  it('escapes HTML metacharacters', () => {
    expect(escapeHtml(`<a href="x">&'</a>`)).toBe(
      '&lt;a href=&quot;x&quot;&gt;&amp;&#39;&lt;/a&gt;',
    )
  })
})

describe('exportFilename', () => {
  it('sanitizes the document name and prefixes the analysis id', () => {
    expect(exportFilename(baseReport, 'html')).toBe(
      'samanta-report-a-b-notice-12345678.html',
    )
  })

  it('falls back to a safe default name', () => {
    expect(exportFilename({}, 'json')).toBe('samanta-report-document-report.json')
  })
})

describe('buildReportJson', () => {
  it('includes report data and excludes the capability token', () => {
    const parsed = JSON.parse(
      buildReportJson(baseReport, new Date('2026-12-31T12:00:00.000Z')),
    )
    expect(parsed.export_schema).toBe('samanta-report-v1')
    expect(parsed.exported_at).toBe('2026-12-31T12:00:00.000Z')
    expect(parsed.report.analysis_id).toBe('12345678-abcd')
    expect(parsed.report.capability_token).toBeUndefined()
    expect(JSON.stringify(parsed)).not.toContain('must-not-leak')
    expect(parsed.disclaimer).toContain('not a legal or WCAG compliance certification')
  })
})

describe('buildReportHtml', () => {
  it('produces standalone HTML with provenance and coverage details', () => {
    const html = buildReportHtml(baseReport, {
      exportedAt: new Date('2026-12-31T12:00:00.000Z'),
    })
    expect(html).toContain('<!doctype html>')
    expect(html).toContain('Accessibility Gap Audit Report')
    expect(html).toContain('Deterministic fallback was used')
    expect(html).toContain('missing_credentials')
    expect(html).toContain('100% (12 of 12 checks)')
    expect(html).toContain('[gl-002]')
    expect(html).toContain('Not assessed')
    expect(html).toContain('Simpler text')
    expect(html).not.toContain('must-not-leak')
  })

  it('escapes untrusted document content everywhere', () => {
    const html = buildReportHtml(baseReport, {
      exportedAt: new Date('2026-12-31T12:00:00.000Z'),
    })
    expect(html).not.toContain('<script>alert')
    expect(html).not.toContain('<img src=x')
    expect(html).not.toContain('<to>')
    expect(html).toContain('&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;')
    expect(html).toContain('&lt;img src=x onerror=alert(1)&gt;')
    expect(html).toContain('Hard &lt;to&gt; read')
  })

  it('shows Limited assessment when no numeric score exists', () => {
    const html = buildReportHtml(
      {
        ...baseReport,
        score: null,
        score_label: null,
        coverage_percent: 50,
        coverage_status: 'limited',
        fallback_flag: false,
        actual_provider: 'deterministic',
      },
      { exportedAt: new Date('2026-12-31T12:00:00.000Z') },
    )
    expect(html).toContain('Limited assessment')
    expect(html).toContain('No numeric score was issued')
    expect(html).not.toContain('Deterministic fallback was used')
  })
})
