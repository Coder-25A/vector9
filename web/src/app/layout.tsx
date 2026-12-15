import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Vector9 — VALORANT & Game Changers Tactical Scouting",
  description: "Visual-first pre-match utility placement, linked setup co-occurrence, and Operator/Odin scouting.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
