import type { Metadata } from "next";
import { Fraunces, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";

// Body text (Figma "Jakarta"). Variable font, so no weights are listed.
const jakarta = Plus_Jakarta_Sans({
  variable: "--font-jakarta",
  subsets: ["latin"],
  display: "swap",
});

// Headings (Figma "Fraunces" SemiBold + SemiBold Italic). The SOFT and WONK axes are
// pinned in globals.css with font-variation-settings.
const fraunces = Fraunces({
  variable: "--font-fraunces",
  subsets: ["latin"],
  style: ["normal", "italic"],
  axes: ["SOFT", "WONK"],
  display: "swap",
});

export const metadata: Metadata = {
  title: { default: "Sahi Deal", template: "%s · Sahi Deal" },
  description:
    "Find the best current offers from stores in the Kathmandu Valley.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${jakarta.variable} ${fraunces.variable} h-full antialiased`}
    >
      <body className="flex min-h-dvh flex-col bg-background font-sans text-body text-foreground">
        {children}
      </body>
    </html>
  );
}
