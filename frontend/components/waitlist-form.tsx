'use client'

import { type FormEvent, useState } from 'react'
import { ArrowRight, LockKeyhole } from 'lucide-react'
import { submitWaitlistSignup } from '@/lib/revenue-api'

export default function WaitlistForm() {
  const [email, setEmail] = useState('')
  const [consent, setConsent] = useState(false)
  const [website, setWebsite] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setMessage('')
    if (!consent) {
      setError('Please check the consent box before signing up.')
      return
    }

    setSubmitting(true)
    try {
      const result = await submitWaitlistSignup({ email, consent: true, website })
      setMessage(result.message)
      setEmail('')
      setConsent(false)
    } catch (submissionError) {
      setError(submissionError instanceof Error ? submissionError.message : 'We could not submit your signup. Please try again later.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form className="waitlist-form" onSubmit={handleSubmit} aria-label="Product update waitlist" aria-busy={submitting}>
      <label className="sr-only" htmlFor="waitlist-email">Email address</label>
      <input id="waitlist-email" name="email" type="email" autoComplete="email" maxLength={254} required placeholder="you@company.com" value={email} onChange={(event) => setEmail(event.target.value)} aria-describedby="waitlist-status waitlist-privacy" />
      <button type="submit" disabled={submitting}>{submitting ? 'Submitting…' : 'Join the waitlist'} <ArrowRight size={15} /></button>
      <label className="consent-row"><input name="consent" type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} /> <span>I agree to receive occasional product updates. I can ask to be removed at any time.</span></label>
      <div className="honeypot" aria-hidden="true"><label htmlFor="waitlist-website">Leave this field empty</label><input id="waitlist-website" name="website" type="text" tabIndex={-1} autoComplete="off" value={website} onChange={(event) => setWebsite(event.target.value)} /></div>
      <p className="privacy-note" id="waitlist-privacy"><LockKeyhole size={12} /> Email and consent record are stored in the site owner's managed database for updates. No address list is public.</p>
      <p className="waitlist-status" id="waitlist-status" role={error ? 'alert' : 'status'} aria-live="polite">{error || message}</p>
    </form>
  )
}
