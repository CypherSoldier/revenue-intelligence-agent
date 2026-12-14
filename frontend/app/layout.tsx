import type { Metadata, Viewport } from 'next'
import './globals.css'
import './landing-page.css'

export const metadata: Metadata = {
  title: 'Revenue Investigation — Synthetic Data Prototype',
  description: 'Explore a transparent revenue investigation prototype using synthetic January–June 2025 South African data in ZAR.',
}

export const viewport: Viewport = {
  colorScheme: 'light',
  themeColor: '#f7f8fa',
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    <html lang="en">
      <body className="antialiased">
        {children}
      </body>
    </html>
  )
}
