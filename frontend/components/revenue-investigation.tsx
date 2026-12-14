'use client'

import {
  AlertCircle,
  Check,
  CircleAlert,
  Clock3,
  Database,
  FileText,
  Eye,
  Play,
  Search,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react'
import { type FormEvent, useEffect, useRef, useState } from 'react'
import Link from 'next/link'

import {
  ApiHealth,
  EvidenceReference,
  checkApiHealth,
  createRun,
  deleteRun,
  getRun,
  InvestigationRun,
  PlanStep,
  RevenueApiError,
  retryRun,
} from '@/lib/revenue-api'

type HealthState =
  | { phase: 'checking' }
  | { phase: 'online'; data: ApiHealth }
  | { phase: 'offline'; message: string }

const RUN_HISTORY_KEY = 'revenue-investigation-run-history-v1'
const TERMINAL_RUN_STATUSES: InvestigationRun['status'][] = [
  'completed',
  'needs_input',
  'failed',
]

function statusLabel(status: string) {
  return status.replaceAll('_', ' ')
}

function StatusIcon({ status }: { status: PlanStep['status'] }) {
  if (status === 'completed') {
    return <span className="status-icon complete"><Check size={13} strokeWidth={3} /></span>
  }
  if (status === 'failed' || status === 'needs_input') {
    return <span className="status-icon attention"><CircleAlert size={14} /></span>
  }
  if (status === 'running') {
    return <span className="status-icon running"><span className="status-spinner" /></span>
  }
  return <span className="status-icon pending"><Clock3 size={14} /></span>
}

function InvestigationSteps({ run }: { run: InvestigationRun | null }) {
  if (!run) {
    return <p className="empty-state compact">Submit a question to create an investigation run.</p>
  }
  if (run.steps.length === 0) {
    return (
      <p className="empty-state compact">
        {run.status === 'queued'
          ? 'This run is saved and waiting to start.'
          : run.status === 'needs_input'
            ? 'The question needs clarification before analysis can begin.'
            : run.status === 'failed'
              ? 'The run stopped before a complete plan was saved.'
              : 'The plan is being prepared.'}
      </p>
    )
  }

  return (
    <div className="steps-list">
      {run.steps
        .slice()
        .sort((a, b) => a.sequence - b.sequence)
        .map((step) => (
          <div className="step-row" key={step.step_id}>
            <div className="step-index">{String(step.sequence).padStart(2, '0')}</div>
            <StatusIcon status={step.status} />
            <div className="step-copy">
              <strong>{step.title}</strong>
              <span>{step.summary}</span>
            </div>
            <span className={`step-status status-${step.status.replace('_', '-')}`}>
              {statusLabel(step.status)}
            </span>
          </div>
        ))}
    </div>
  )
}

function QueryReferences({ run }: { run: InvestigationRun | null }) {
  if (!run || run.query_references.length === 0) {
    return (
      <p className="empty-state query-empty">
        SQL and result references will appear here when a query has run.
      </p>
    )
  }

  return (
    <div className="query-reference-list">
      {run.query_references.map((query) => (
        <details className="query-reference" key={query.id}>
          <summary>
            <span>{query.status.replace('_', ' ')} query</span>
            <span>{query.row_count === null ? 'Rows not recorded' : `${query.row_count} rows`}</span>
          </summary>
          <div className="query-reference-meta">
            Step {query.step_id} · {query.executed_at ? `Executed ${new Date(query.executed_at).toLocaleString()}` : 'Not executed'} · Ref {query.id.slice(0, 8)}
          </div>
          <code>{query.sql}</code>
        </details>
      ))}
    </div>
  )
}

function EvidenceCard({ evidence }: { evidence: EvidenceReference }) {
  const entries = Object.entries(evidence.values)
  const currency = evidence.currency ?? 'USD'
  const isRevenue = evidence.metric.toLocaleLowerCase().includes('revenue')
  return (
    <article className="evidence-card" id={`evidence-${evidence.id}`}>
      <div className="evidence-heading">
        <strong>{evidence.label}</strong>
        <span>{evidence.period}</span>
      </div>
      <p>{evidence.summary}</p>
      <div className="evidence-meta">Metric: {evidence.metric} · Query ref {evidence.query_id.slice(0, 8)}</div>
      {entries.length > 0 && (
        <dl className="evidence-values">
          {entries.map(([name, value]) => (
            <div key={name}>
              <dt>{name.replaceAll('_', ' ')}</dt>
              <dd>{value === null ? '—' : typeof value === 'number'
                ? new Intl.NumberFormat(currency === 'ZAR' ? 'en-ZA' : 'en-US', isRevenue ? { style: 'currency', currency, maximumFractionDigits: 0 } : {}).format(value)
                : String(value)}</dd>
            </div>
          ))}
        </dl>
      )}
    </article>
  )
}

function evidenceKey(evidence: EvidenceReference) {
  const values = Object.entries(evidence.values).sort(([a], [b]) => a.localeCompare(b))
  return JSON.stringify([evidence.metric, evidence.period, evidence.currency ?? 'USD', values])
}

function EvidenceViewer({
  evidence,
  onClose,
}: {
  evidence: EvidenceReference[]
  onClose: () => void
}) {
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [onClose])

  const uniqueEvidence = Array.from(
    new Map(evidence.map((item) => [evidenceKey(item), item])).values(),
  )

  return (
    <div className="evidence-modal-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose()
    }}>
      <section className="evidence-modal" role="dialog" aria-modal="true" aria-labelledby="evidence-dialog-title">
        <header className="evidence-modal-header">
          <div><h2 id="evidence-dialog-title">Supporting evidence</h2><p>{uniqueEvidence.length} unique result {uniqueEvidence.length === 1 ? 'row' : 'rows'}</p></div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Close evidence"><X size={18} /></button>
        </header>
        <div className="evidence-modal-list">
          {uniqueEvidence.map((item) => <EvidenceCard evidence={item} key={evidenceKey(item)} />)}
        </div>
      </section>
    </div>
  )
}

function DeleteRunDialog({
  run,
  isDeleting,
  onCancel,
  onConfirm,
}: {
  run: InvestigationRun
  isDeleting: boolean
  onCancel: () => void
  onConfirm: () => void
}) {
  const cancelButton = useRef<HTMLButtonElement>(null)
  const dialog = useRef<HTMLElement>(null)
  useEffect(() => {
    if (isDeleting) dialog.current?.querySelector<HTMLButtonElement>('.confirm-delete')?.focus()
    else cancelButton.current?.focus()
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        if (!isDeleting) onCancel()
        return
      }
      if (event.key !== 'Tab') return
      const buttons = dialog.current?.querySelectorAll<HTMLButtonElement>('button:not(:disabled)')
      if (!buttons?.length) return
      const first = buttons[0]
      const last = buttons[buttons.length - 1]
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault()
        last.focus()
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault()
        first.focus()
      }
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [isDeleting, onCancel])

  return (
    <div className="confirm-modal-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget && !isDeleting) onCancel()
    }}>
      <section ref={dialog} className="confirm-modal" role="alertdialog" aria-modal="true" aria-labelledby="delete-run-title" aria-describedby="delete-run-description">
        <div className="confirm-modal-icon"><Trash2 size={18} /></div>
        <h2 id="delete-run-title">Delete this investigation?</h2>
        <p id="delete-run-description">This removes the saved run from the server and recent investigations in this browser. This can’t be undone.</p>
        <div className="confirm-run-question">“{run.question}”</div>
        <div className="confirm-modal-actions">
          <button ref={cancelButton} className="confirm-cancel" type="button" onClick={onCancel} disabled={isDeleting}>Cancel</button>
          <button className="confirm-delete" type="button" onClick={onConfirm} disabled={isDeleting}>
            {isDeleting ? <><span className="button-spinner" aria-hidden="true" />Deleting…</> : <><Trash2 size={14} />Delete investigation</>}
          </button>
        </div>
      </section>
    </div>
  )
}

function ReportPanel({
  run,
  onViewEvidence,
}: {
  run: InvestigationRun | null
  onViewEvidence: (evidenceIds?: string[]) => void
}) {
  if (!run?.report) {
    return (
      <div className="panel findings-panel empty-report" aria-live="polite">
        <div className="empty-report-icon"><FileText size={18} /></div>
        <h3>{run ? `Run ${statusLabel(run.status)}` : 'No report yet'}</h3>
        <p>
          {!run
            ? 'Submit a question to create a saved investigation.'
            : run.status === 'needs_input'
              ? 'Please clarify the question, then start a new investigation.'
              : run.status === 'failed'
                ? 'This run did not produce a complete report.'
                : 'The investigation is running. Its report will appear here when ready.'}
        </p>
        {run?.clarification && (
          <div className="clarification-message" role="status">
            <CircleAlert size={15} /><span>{run.clarification}</span>
          </div>
        )}
        {run?.failure && (
          <div className="run-failure" role="alert">
            <AlertCircle size={15} />
            <span><strong>{run.failure.code}:</strong> {run.failure.message}</span>
          </div>
        )}
      </div>
    )
  }

  const evidenceById = new Map(run.evidence_references.map((item) => [item.id, item]))
  return (
    <div className="panel findings-panel">
      <div className="finding-head">
        <div>
          <span className="finding-kicker">Investigation report</span>
          <h3>Findings</h3>
          <p>{run.report.answer}</p>
        </div>
      </div>

      {run.report.findings.length > 0 && (
        <div className="report-findings">
          {run.report.findings.map((finding, index) => {
            const findingEvidence = finding.evidence_ids
              .map((id) => evidenceById.get(id))
              .filter((item): item is EvidenceReference => item !== undefined)
            const uniqueFindingEvidence = new Set(findingEvidence.map(evidenceKey)).size
            return (
              <article className="report-finding" key={`${index}-${finding.text}`}>
                <span className="rank">{String(index + 1).padStart(2, '0')}</span>
                <div>
                  <p>{finding.text}</p>
                  {finding.evidence_ids.length > 0 && (
                    <div className="finding-evidence-links">
                      <span className="finding-evidence-count">
                        Supported by {uniqueFindingEvidence} result {uniqueFindingEvidence === 1 ? 'row' : 'rows'}:
                      </span>
                      <button className="text-action" type="button" onClick={() => onViewEvidence(finding.evidence_ids)}>View evidence</button>
                    </div>
                  )}
                </div>
              </article>
            )
          })}
        </div>
      )}

      {run.evidence_references.length > 0 && (
        <div className="report-evidence"><button className="evidence-open-button" type="button" onClick={() => onViewEvidence()}><Eye size={14} /> View supporting evidence <span>{new Set(run.evidence_references.map(evidenceKey)).size} unique rows</span></button></div>
      )}

      {run.report.caveats.length > 0 && (
        <div className="caveat">
          <CircleAlert size={15} />
          <span><strong>Interpretation notes:</strong> {run.report.caveats.join(' ')}</span>
        </div>
      )}

      {run.failure && (
        <div className="run-failure" role="alert">
          <AlertCircle size={15} />
          <span><strong>{run.failure.code}:</strong> {run.failure.message}</span>
        </div>
      )}

      {run.report.findings.some((finding) => finding.evidence_ids.some((id) => !evidenceById.has(id))) && (
        <div className="run-failure" role="status">
          <AlertCircle size={15} />
          <span>Some report evidence references are not available in this run record.</span>
        </div>
      )}
    </div>
  )
}

export function RevenueInvestigation() {
  const [question, setQuestion] = useState('')
  const [health, setHealth] = useState<HealthState>({ phase: 'checking' })
  const [run, setRun] = useState<InvestigationRun | null>(null)
  const [history, setHistory] = useState<InvestigationRun[]>([])
  const [historyLoaded, setHistoryLoaded] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isReloading, setIsReloading] = useState(false)
  const [isRetrying, setIsRetrying] = useState(false)
  const [deletingRunId, setDeletingRunId] = useState<string | null>(null)
  const [runPendingDelete, setRunPendingDelete] = useState<InvestigationRun | null>(null)
  const [evidenceIds, setEvidenceIds] = useState<string[] | null>(null)
  const [validationError, setValidationError] = useState<string | null>(null)
  const [requestError, setRequestError] = useState<string | null>(null)
  const [reloadMessage, setReloadMessage] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    fetchHealth().then((result) => {
      if (active) setHealth(result)
    })
    return () => { active = false }
  }, [])

  useEffect(() => {
    let active = true
    const savedIds = readSavedRunIds()
    Promise.all(savedIds.map((id) => getRun(id).catch(() => null))).then((savedRuns) => {
      if (!active) return
      const availableRuns = savedRuns.filter((saved): saved is InvestigationRun => saved !== null)
      setHistory(availableRuns)
      setRun((current) => current ?? availableRuns[0] ?? null)
      if (availableRuns.length > 0) setQuestion((current) => current || availableRuns[0].question)
      setHistoryLoaded(savedRuns.every((saved) => saved !== null))
      if (savedRuns.some((saved) => saved === null)) {
        setReloadMessage('Some locally saved runs could not be reached. Their history IDs were kept in this browser.')
      }
    })
    return () => { active = false }
  }, [])

  useEffect(() => {
    if (!historyLoaded) return
    try {
      window.localStorage.setItem(RUN_HISTORY_KEY, JSON.stringify(history.map((item) => item.id).slice(0, 10)))
    } catch {
      setReloadMessage('Run history could not be saved in this browser.')
    }
  }, [history, historyLoaded])

  useEffect(() => {
    if (!run || TERMINAL_RUN_STATUSES.includes(run.status)) return
    let active = true
    let refreshing = false
    const timer = window.setInterval(async () => {
      if (refreshing) return
      refreshing = true
      try {
        const latest = await getRun(run.id)
        if (active) {
          setRun((current) => current?.id === latest.id ? latest : current)
          setHistory((current) => mergeRunHistory(current, latest))
        }
      } catch (error) {
        if (active) {
          setReloadMessage(
            error instanceof RevenueApiError
              ? error.message
              : 'The run status could not be refreshed. Retrying…'
          )
        }
      } finally {
        refreshing = false
      }
    }, 1500)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [run?.id, run?.status])

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmedQuestion = question.trim()
    setValidationError(null)
    setRequestError(null)
    setReloadMessage(null)

    if (!trimmedQuestion) {
      setValidationError('Enter a revenue question to continue.')
      return
    }
    if (trimmedQuestion.length > 2000) {
      setValidationError('Questions must be 2,000 characters or fewer.')
      return
    }

    setIsSubmitting(true)
    setRun(null)
    try {
      const created = await createRun(trimmedQuestion)
      setRun(created)
      setHistory((current) => mergeRunHistory(current, created))
    } catch (error) {
      setRequestError(
        error instanceof RevenueApiError
          ? error.message
          : 'The question could not be submitted. Please try again.'
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  async function reloadRun() {
    if (!run) return
    setIsReloading(true)
    setReloadMessage(null)
    try {
      const latest = await getRun(run.id)
      setRun(latest)
      setHistory((current) => mergeRunHistory(current, latest))
    } catch (error) {
      setReloadMessage(
        error instanceof RevenueApiError
          ? error.message
          : 'The saved run could not be reloaded. Please try again.'
      )
    } finally {
      setIsReloading(false)
    }
  }

  async function selectHistoryRun(runId: string) {
    setIsReloading(true)
    setReloadMessage(null)
    try {
      const selected = await getRun(runId)
      setRun(selected)
      setQuestion(selected.question)
      setHistory((current) => mergeRunHistory(current, selected))
      setValidationError(null)
      setRequestError(null)
    } catch (error) {
      setReloadMessage(
        error instanceof RevenueApiError
          ? error.message
          : 'That saved run could not be reloaded.'
      )
      setHistory((current) => current.filter((item) => item.id !== runId))
    } finally {
      setIsReloading(false)
    }
  }

  async function retryFailedRun() {
    if (!run || run.status !== 'failed') return
    setIsRetrying(true)
    setReloadMessage(null)
    try {
      const retried = await retryRun(run.id)
      setRun(retried)
      setQuestion(retried.question)
      setHistory((current) => mergeRunHistory(current, retried))
    } catch (error) {
      setReloadMessage(error instanceof RevenueApiError ? error.message : 'The run could not be retried.')
    } finally {
      setIsRetrying(false)
    }
  }

  function requestDeleteRun(target: InvestigationRun) {
    if (!['completed', 'needs_input', 'failed'].includes(target.status)) return
    setRunPendingDelete(target)
  }

  async function confirmDeleteRun() {
    const target = runPendingDelete
    if (!target) return
    setDeletingRunId(target.id)
    setReloadMessage(null)
    try {
      await deleteRun(target.id)
      const remaining = history.filter((item) => item.id !== target.id)
      setHistory(remaining)
      if (run?.id === target.id) {
        const nextRun = remaining[0] ?? null
        setRun(nextRun)
        setQuestion(nextRun?.question ?? '')
      }
      setRunPendingDelete(null)
    } catch (error) {
      setReloadMessage(error instanceof RevenueApiError ? error.message : 'The saved run could not be deleted.')
      setRunPendingDelete(null)
    } finally {
      setDeletingRunId(null)
    }
  }

  function showEvidence(ids?: string[]) {
    setEvidenceIds(ids ?? [])
  }

  function startNewInvestigation() {
    setRun(null)
    setQuestion('')
    setValidationError(null)
    setRequestError(null)
    setReloadMessage(null)
  }

  const healthLabel = health.phase === 'checking'
    ? 'Checking API'
    : health.phase === 'offline'
      ? 'API unavailable'
      : health.data.model_configured
        ? 'API online · OpenAI ready'
        : 'API online · OpenAI key missing'

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark"><Sparkles size={14} /></span>
          <span>Revenue Intelligence</span>
          <span className="slash">/</span>
          <span className="muted">Investigation</span>
        </div>
        <div className="top-actions">
          <span className={`saved health-${health.phase}`} role="status" aria-live="polite">
            <span className="saved-dot" />{healthLabel}
          </span>
          <span className="avatar" aria-hidden="true">AW</span>
        </div>
      </header>

      <div className="workspace">
        <div className="workspace-heading">
          <div>
            <p className="eyebrow">{run ? `INVESTIGATION / ${run.id.slice(0, 8)}` : 'NEW INVESTIGATION'}</p>
            <h1>Revenue Investigation</h1>
            <p className="lede">Ask a question about the demo revenue data and review the run status.</p>
          </div>
          <div className="workspace-actions">
            {run && <button className="new-investigation-button" type="button" onClick={startNewInvestigation}>New investigation</button>}
          </div>
        </div>

        {health.phase === 'offline' && (
          <div className="api-health-error" role="alert">
            <AlertCircle size={16} /><span>{health.message}</span>
          </div>
        )}

        {history.length > 0 && (
          <section className="history-section" aria-label="Recent saved investigations">
            <div className="history-heading">
              <div><strong>Recent investigations</strong><span>Saved in this browser</span></div>
              <span>{history.length} of 10</span>
            </div>
            <div className="history-list">
              {history.map((item) => (
                <div className="history-row" key={item.id}>
                  <button
                    className={`history-item${run?.id === item.id ? ' selected' : ''}`}
                    type="button"
                    onClick={() => selectHistoryRun(item.id)}
                    disabled={isReloading}
                    aria-current={run?.id === item.id ? 'true' : undefined}
                  >
                    <span className={`history-status history-status-${item.status.replace('_', '-')}`} />
                    <span className="history-copy"><strong>{item.question}</strong><small>{statusLabel(item.status)} · {new Date(item.updated_at).toLocaleString()}</small></span>
                    <span className="history-open">Open</span>
                  </button>
                  <button className="history-delete" type="button" onClick={() => requestDeleteRun(item)} disabled={deletingRunId === item.id || !['completed', 'needs_input', 'failed'].includes(item.status)} aria-label={`Delete investigation: ${item.question}`} title="Delete saved investigation"><Trash2 size={14} /></button>
                </div>
              ))}
            </div>
          </section>
        )}

        <section className="question-section" aria-labelledby="question-title">
          <div className="section-label">
            <span className="label-number">01</span>
            <div><h2 id="question-title">Question</h2><p>What would you like to understand?</p></div>
          </div>

          <form onSubmit={onSubmit} noValidate>
            <div className="question-card">
              <div className="question-icon"><Search size={18} /></div>
              <label className="sr-only" htmlFor="revenue-question">Revenue question</label>
              <textarea
                id="revenue-question"
                className="question-input"
                value={question}
                onChange={(event) => {
                  setQuestion(event.target.value)
                  setValidationError(null)
                  setRequestError(null)
                }}
                placeholder="How did total revenue change in Q2 2025 compared with Q1 2025?"
                maxLength={2000}
                rows={2}
                aria-invalid={Boolean(validationError || requestError)}
                aria-describedby={validationError || requestError ? 'question-error' : 'question-help'}
              />
              <button className="submit-button" type="submit" disabled={isSubmitting}>
                {isSubmitting ? <span className="button-spinner" aria-hidden="true" /> : <Play size={14} fill="currentColor" />}
                {isSubmitting ? 'Submitting' : 'Investigate'}
              </button>
            </div>
            <div className="question-form-meta">
              <span id="question-help">Questions are limited to the synthetic January–June 2025 South African revenue dataset.</span>
              <span>{question.length}/2000</span>
            </div>
              <p className="question-disclosure">Do not submit personal or confidential information. Your question and its query evidence are processed by the configured model provider and saved with the run. Read the <Link href="/privacy">privacy notice</Link> and <Link href="/terms">demo terms</Link>.</p>
            {(validationError || requestError) && (
              <div className="request-error" id="question-error" role="alert">
                <AlertCircle size={15} /><span>{validationError ?? requestError}</span>
              </div>
            )}
          </form>

          <div className="question-meta">
            <span><Database size={13} /> Synthetic revenue dataset</span>
            <span className="meta-divider" />
            <span>Calendar quarters · ZAR · by province</span>
          </div>
        </section>

        {run && (
          <section className="run-summary" aria-label="Saved run status" aria-live="polite">
            <div className="run-summary-copy">
              <span className={`complete-pill run-status-${run.status.replace('_', '-')}`}>
                {run.status === 'completed' && <Check size={12} />}
                {run.status === 'failed' && <CircleAlert size={12} />}
                {statusLabel(run.status)}
              </span>
              <span className="run-summary-question">{run.question}</span>
              <span className="run-summary-id">Saved run · {run.id}</span>
            </div>
            <div className="run-summary-actions">
              {run.status === 'failed' && <button className="reload-button" type="button" onClick={retryFailedRun} disabled={isRetrying || isSubmitting}>{isRetrying ? 'Retrying…' : 'Retry run'}</button>}
              <button className="reload-button" type="button" onClick={reloadRun} disabled={isReloading || isSubmitting}>{isReloading ? 'Reloading…' : 'Reload saved run'}</button>
              {['completed', 'needs_input', 'failed'].includes(run.status) && <button className="history-delete summary-delete" type="button" onClick={() => requestDeleteRun(run)} disabled={deletingRunId === run.id} aria-label="Delete saved run" title="Delete saved run"><Trash2 size={15} /></button>}
            </div>
          </section>
        )}
        {reloadMessage && <div className="reload-message" role="status">{reloadMessage}</div>}

        {isSubmitting && <p className="loading-message" role="status" aria-live="polite">Creating and loading the saved run…</p>}

        <div className="content-grid">
          <section className="investigation-section" aria-labelledby="investigation-title">
            <div className="section-label">
              <span className="label-number">02</span>
              <div><h2 id="investigation-title">Investigation path</h2><p>Steps and query activity for this run</p></div>
              {run && <span className={`complete-pill run-status-${run.status.replace('_', '-')}`}>{statusLabel(run.status)}</span>}
            </div>
            <div className="panel investigation-panel">
              {run?.plan_summary && <div className="run-plan"><strong>Plan</strong><span>{run.plan_summary}</span></div>}
              <div className="panel-top">
                <span className="panel-caption"><Play size={12} fill="currentColor" /> Investigation path</span>
                <span className="duration">{run ? `Updated ${new Date(run.updated_at).toLocaleTimeString()}` : 'Waiting for a question'}</span>
              </div>
              <InvestigationSteps run={run} />
              <div className="query-detail">
                <div className="query-top">
                  <span><Database size={13} /> Query references</span>
                  <span className="query-state">{run?.query_references.length ?? 0} recorded</span>
                </div>
                {run?.query_references.length ? (
                  <p className="query-help">SQL is read-only. A <code>?</code> marks a safely bound filter value; returned values are shown in the evidence cards.</p>
                ) : null}
                <QueryReferences run={run} />
              </div>
            </div>
          </section>

          <section className="findings-section" aria-labelledby="findings-title">
            <div className="section-label">
              <span className="label-number">03</span>
              <div><h2 id="findings-title">Findings</h2><p>Evidence-backed results for this run</p></div>
            </div>
            <ReportPanel run={run} onViewEvidence={showEvidence} />
          </section>
        </div>
      </div>
      {run && evidenceIds !== null && <EvidenceViewer evidence={run.evidence_references.filter((item) => evidenceIds.length === 0 || evidenceIds.includes(item.id))} onClose={() => setEvidenceIds(null)} />}
      {runPendingDelete && <DeleteRunDialog run={runPendingDelete} isDeleting={deletingRunId === runPendingDelete.id} onCancel={() => setRunPendingDelete(null)} onConfirm={confirmDeleteRun} />}
    </main>
  )
}

function readSavedRunIds(): string[] {
  try {
    const stored = window.localStorage.getItem(RUN_HISTORY_KEY)
    const parsed: unknown = stored ? JSON.parse(stored) : []
    if (!Array.isArray(parsed)) return []
    return parsed.filter((item): item is string => typeof item === 'string').slice(0, 10)
  } catch {
    return []
  }
}

function mergeRunHistory(current: InvestigationRun[], latest: InvestigationRun): InvestigationRun[] {
  return [latest, ...current.filter((item) => item.id !== latest.id)].slice(0, 10)
}

async function fetchHealth(): Promise<HealthState> {
  try {
    const data = await checkApiHealth()
    if (data.status !== 'ok') return { phase: 'offline', message: 'The API health check did not return an OK status.' }
    return { phase: 'online', data }
  } catch (error) {
    return {
      phase: 'offline',
      message: error instanceof RevenueApiError ? error.message : 'The API health check failed.',
    }
  }
}

export default RevenueInvestigation
