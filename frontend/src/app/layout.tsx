import type { Metadata } from "next";
import type { ReactNode } from "react";

import "./globals.css";

export const metadata: Metadata = {
  title: "Modular Ingest Platform",
  description: "Lean operational frontend for the FastAPI ingestion backend."
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <div className="shell">
          <main>{children}</main>
        </div>
      </body>
    </html>
  );
}
