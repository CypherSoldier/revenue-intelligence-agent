import Link from 'next/link'

export default function TermsPage() {
  return (
    <main className="policy-page">
      <Link className="policy-back" href="/">← Revenue Investigation</Link>
      <p className="policy-review">Draft for owner and legal review before promotion</p>
      <h1>Demo terms and acceptable use</h1>
      <p className="policy-updated">Last updated: December 1, 2026</p>
      <p>This is an experimental prototype for demonstration. It uses a synthetic January–June 2025 revenue dataset denominated in South African rand (ZAR) and grouped across South Africa&apos;s nine provinces. The figures do not represent actual regional revenue. It does not connect to client data, accept uploads, or provide production business services.</p>
      <h2>Use the demo appropriately</h2>
      <ul>
        <li>Submit questions about the synthetic demo data only. Do not enter personal, confidential, regulated, or client information.</li>
        <li>Do not attempt to disrupt the service, bypass usage controls, probe for other users’ information, or use it unlawfully.</li>
        <li>Results are descriptive comparisons. They may be incomplete or incorrect and do not prove why a change occurred. Independently verify results before relying on them.</li>
        <li>The demo may be unavailable, reset, or changed without notice. No uptime, support, or business outcome is promised.</li>
      </ul>
      <p>These draft terms have not received legal review. The site owner must review them for the intended jurisdictions and release before promotion.</p>
    </main>
  )
}
