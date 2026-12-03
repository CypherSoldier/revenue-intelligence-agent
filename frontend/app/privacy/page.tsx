import Link from 'next/link'

const contactEmail = process.env.NEXT_PUBLIC_CONTACT_EMAIL?.trim()

export default function PrivacyPage() {
  return (
    <main className="policy-page">
      <Link className="policy-back" href="/">← Revenue Investigation</Link>
      <p className="policy-review">Draft for owner and legal review before promotion</p>
      <h1>Privacy notice</h1>
      <p className="policy-updated">Last updated: December 1, 2026</p>
      <p>This prototype uses synthetic revenue data. It is not intended for confidential, personal, or client business information.</p>

      <h2>Waitlist information</h2>
      <p>If you join the optional waitlist, we store your email address and record when you consented and which version of the consent text you saw. We use these details only to manage the waitlist and send occasional product updates. The hosting service also processes ordinary connection metadata, which may include your IP address, to deliver and protect the site. We do not publicly expose the list or send email addresses to analytics.</p>

      <h2>Storage and retention</h2>
      <p>Waitlist records are stored in the managed PostgreSQL database configured by the site owner for this deployment. The owner must name the selected database provider here before promotion. Records are retained while the waitlist is active and deleted when you ask to be removed or when the waitlist closes. The owner performs export and deletion through restricted database administration access; public API routes do not expose signup records.</p>

      <h2>Demo questions and model processing</h2>
      <p>Questions submitted in the demo, along with the bounded query evidence used to answer them, are stored in backend run metadata and sent to the configured Gemini model provider to produce the investigation. The demo dataset is synthetic; do not submit confidential, personal, or client information. Hosting and model providers may process technical request metadata under their own terms. No analytics service is configured by this frontend.</p>

      <h2>Your choices and contact</h2>
      <p>You can withdraw from the waitlist and request deletion of your email by contacting the site owner. {contactEmail ? <>Contact: <a href={`mailto:${contactEmail}`}>{contactEmail}</a>.</> : <strong>The owner must set NEXT_PUBLIC_CONTACT_EMAIL before promotion; a contact address is not configured yet.</strong>}</p>
      <p>This prototype notice is not legal advice and has not received legal review. The owner must verify the storage provider, retention practice, and applicable requirements before public promotion.</p>
    </main>
  )
}
