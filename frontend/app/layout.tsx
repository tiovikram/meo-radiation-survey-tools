import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Radiation Survey Tools",
  description:
    "Orbital radiation environment survey tools: TID, SEE, atomic oxygen, internal charging",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
