import Link from 'next/link'
import { ArrowDownRight, ArrowRight, BarChart3, Check, ChevronRight, CircleHelp, Database, FileCode2, LockKeyhole, MessageSquareText, Search, ShieldCheck } from 'lucide-react'
import WaitlistForm from '@/components/waitlist-form'

const contactEmail = process.env.NEXT_PUBLIC_CONTACT_EMAIL?.trim()

const steps = [
  { number: '01', icon: MessageSquareText, title: 'Ask a revenue question', text: 'Start with a clear question about the numbers you want to compare.' },
  { number: '02', icon: Search, title: 'Review the investigation', text: 'See the analysis plan and how the comparison is organized.' },
  { number: '03', icon: ShieldCheck, title: 'Verify the evidence', text: 'Inspect the query and supporting results before drawing conclusions.' },
]

function MiniChart() {
  return (
    <div className="mini-chart" role="img" aria-label="Synthetic net revenue comparison: Q1 2025, 1.2 million dollars; Q2 2025, 1 million dollars">
      <div className="chart-axis-labels"><span>$1.5M</span><span>$1.0M</span><span>$0.5M</span><span>$0</span></div>
      <div className="chart-plot">
        <i className="chart-grid grid-one" /><i className="chart-grid grid-two" /><i className="chart-grid grid-three" />
        <div className="plot-bars"><div className="plot-bar-wrap"><span className="plot-value">$1.2M</span><div className="plot-bar bar-q1" /><span className="plot-label">Q1 2025</span></div><div className="plot-bar-wrap"><span className="plot-value">$1.0M</span><div className="plot-bar bar-q2" /><span className="plot-label">Q2 2025</span></div></div>
      </div>
    </div>
  )
}

function InvestigationPreview() {
  return (
    <div className="preview-frame" role="group" aria-label="Illustrative product preview using seeded synthetic figures">
      <div className="preview-topbar"><div className="preview-brand"><span className="preview-mark"><BarChart3 size={15} /></span><span>Revenue Investigation</span></div><span className="preview-badge"><i />Synthetic demo data</span></div>
      <div className="preview-body">
        <div className="preview-title-row"><div><span className="preview-eyebrow">INVESTIGATION / 001</span><h2>Revenue overview</h2></div><span className="preview-date">Jan – Jun 2025 <ChevronRight size={13} /></span></div>
        <div className="preview-question"><span className="question-symbol"><MessageSquareText size={15} /></span><div><small>QUESTION</small><p>How did net revenue change from Q1 to Q2?</p></div></div>
        <div className="preview-columns">
          <div className="preview-main-column">
            <div className="metric-card"><div className="metric-top"><span>Net revenue</span><span className="metric-tag"><ArrowDownRight size={12} /> 16.7%</span></div><div className="metric-values"><div><strong>$1.2M</strong><small>Q1 2025</small></div><span className="metric-arrow"><ArrowRight size={16} /></span><div><strong>$1.0M</strong><small>Q2 2025</small></div></div><MiniChart /></div>
            <div className="analysis-card"><div className="card-heading"><span className="heading-icon"><Check size={13} /></span><div><strong>Analysis plan</strong><small>3 steps · descriptive comparison</small></div></div><div className="analysis-steps"><span><i>1</i> Compare Q1 and Q2 net revenue</span><span><i>2</i> Group results by region</span><span><i>3</i> Review supporting query</span></div></div>
          </div>
          <aside className="evidence-card"><div className="evidence-heading"><div><span className="evidence-icon"><Database size={14} /></span><strong>Evidence</strong></div><span className="result-count">2 results</span></div><div className="evidence-row"><span>Q1 2025</span><strong>$1,200,000</strong></div><div className="evidence-row"><span>Q2 2025</span><strong>$1,000,000</strong></div><div className="evidence-note"><CircleHelp size={13} /><span>Describes the change only; it does not establish why revenue changed.</span></div><div className="query-snippet"><div className="query-label"><FileCode2 size={12} /> QUERY REFERENCE · ILLUSTRATIVE</div><code><span>SELECT</span> CAST(strftime('%Y', month_start) AS TEXT)<br />|| '-Q' || ((CAST(strftime('%m', month_start)<br />AS INTEGER) - 1) / 3 + 1) AS quarter,<br /><span>SUM</span>(net_revenue_usd) <span>FROM</span> monthly_sales<br /><span>WHERE</span> month_start &gt;= '2025-01-01'<br /><span>AND</span> month_start &lt; '2025-07-01'<br /><span>GROUP BY</span> quarter <span>ORDER BY</span> quarter</code></div></aside>
        </div>
        <div className="preview-footnote"><LockKeyhole size={12} /> Prototype using synthetic data · No client data connection</div>
      </div>
    </div>
  )
}

export function RevenueInvestigation() {
  return (
    <main className="landing-page">
      <header className="site-header"><a className="wordmark" href="#top" aria-label="Revenue Investigation Agent home"><span className="wordmark-icon"><BarChart3 size={17} /></span><span>Revenue <b>Investigation</b></span></a><nav className="desktop-nav" aria-label="Main navigation"><a href="#how-it-works">How it works</a><a href="#demo-data">Demo data</a><a href="#contact">Contact</a></nav><Link className="header-cta" href="/demo">Try the demo <ArrowRight size={15} /></Link></header>

      <section className="hero-section" id="top"><div className="hero-copy"><div className="eyebrow-pill"><span /> Prototype using synthetic data</div><h1>Investigate revenue changes. <em>See the evidence.</em></h1><p className="hero-description">A transparent analysis concept for business teams. Explore a revenue comparison, follow the investigation plan, and inspect the evidence behind the numbers.</p><div className="hero-actions"><Link className="button-primary" href="/demo">Try the demo <ArrowRight size={16} /></Link><a className="button-secondary" href="#waitlist">Join the waitlist</a></div><div className="hero-assurance"><ShieldCheck size={15} /> Sample data only. No client database connection.</div></div><div className="hero-preview" id="demo"><div className="preview-orbit orbit-a" /><div className="preview-orbit orbit-b" /><InvestigationPreview /></div></section>

      <section className="how-section" id="how-it-works"><div className="section-intro"><span className="section-kicker">A clearer way to explore</span><h2>From question to evidence, in view.</h2><p>Every part of the investigation is visible, so analysts can review the steps instead of taking an answer on trust.</p></div><div className="steps-grid">{steps.map(({ number, icon: Icon, title, text }) => <article className="how-card" key={number}><div className="how-card-top"><span className="how-icon"><Icon size={18} /></span><span>{number}</span></div><h3>{title}</h3><p>{text}</p></article>)}</div></section>

      <section className="scope-section" id="demo-data"><div className="scope-copy"><span className="section-kicker">Demo scope</span><h2>Know what these numbers can—and can&apos;t—say.</h2><p>This prototype uses one deliberately limited synthetic dataset to demonstrate transparent comparisons, not to make decisions or explain causality.</p></div><div className="scope-details"><div className="scope-row"><span className="scope-check"><Check size={14} /></span><div><strong>One synthetic dataset</strong><small>No connection to client or company databases.</small></div></div><div className="scope-row"><span className="scope-check"><Check size={14} /></span><div><strong>January–June 2025</strong><small>Net revenue grouped by region.</small></div></div><div className="scope-row"><span className="scope-check"><Check size={14} /></span><div><strong>Descriptive comparisons</strong><small>Shows what changed, not why it changed.</small></div></div></div></section>

      <section className="waitlist-section" id="waitlist"><div className="waitlist-copy"><span className="section-kicker">Stay in the loop</span><h2>Interested in what comes next?</h2><p>Leave an email to express interest in occasional product updates. We collect only your email and consent record for that purpose. See the <Link href="/privacy">privacy notice</Link> before submitting.</p></div><WaitlistForm /></section>

      <footer className="site-footer" id="contact"><a className="footer-wordmark" href="#top">Revenue Investigation Agent</a><span className="footer-note">A transparent revenue-analysis prototype.</span><nav aria-label="Footer navigation"><Link href="/privacy">Privacy</Link><Link href="/terms">Demo terms</Link>{contactEmail ? <a href={`mailto:${contactEmail}`}>{contactEmail}</a> : <span className="contact-placeholder">Contact email not configured</span>}</nav><span className="footer-copyright">© {new Date().getFullYear()}</span></footer>
    </main>
  )
}

export default RevenueInvestigation
