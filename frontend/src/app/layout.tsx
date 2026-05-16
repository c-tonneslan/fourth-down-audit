import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "4th-Down Audit",
  description:
    "Win-probability audit of every NFL 4th-down decision. Coach rankings with bootstrap confidence intervals.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col bg-slate-50 text-slate-900">
        <header className="border-b border-slate-200 bg-white">
          <div className="mx-auto max-w-6xl px-6 py-4 flex items-center justify-between">
            <Link href="/" className="font-semibold tracking-tight text-slate-900">
              4th-Down Audit
            </Link>
            <nav className="flex gap-5 text-sm text-slate-600">
              <Link href="/" className="hover:text-slate-900">Leaderboard</Link>
              <Link href="/methodology" className="hover:text-slate-900">Methodology</Link>
              <a
                href="https://github.com/c-tonneslan/fourth-down-audit"
                className="hover:text-slate-900"
                target="_blank"
                rel="noreferrer"
              >
                GitHub
              </a>
            </nav>
          </div>
        </header>
        <main className="flex-1">{children}</main>
        <footer className="border-t border-slate-200 bg-white text-xs text-slate-500">
          <div className="mx-auto max-w-6xl px-6 py-4 flex flex-col gap-1 sm:flex-row sm:justify-between">
            <span>Data: nflverse pbp. WP model log-loss 0.465 vs nflfastR 0.463 on 2024.</span>
            <span>Built by Charlie Tonneslan</span>
          </div>
        </footer>
      </body>
    </html>
  );
}
