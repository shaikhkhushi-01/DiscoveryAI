import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "DiscoveryAI",
  description: "Explore scientific literature, trace evidence, examine research opportunities, and develop testable hypotheses within an indexed corpus.",
  applicationName: "DiscoveryAI",
  keywords: ["scientific literature", "research discovery", "evidence retrieval", "knowledge graph", "research opportunities"],
  openGraph: {
    title: "DiscoveryAI — Scientific Research Workspace",
    description: "Evidence-grounded exploration of scientific literature and research opportunities.",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
