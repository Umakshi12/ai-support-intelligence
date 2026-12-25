import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Support Intelligence | Review workspace",
  description: "Evidence-grounded support response review and approval workspace.",
  referrer: "no-referrer",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}