import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "RAG Compliance Engine — Analyse de Conformité Multi-Départements",
  description:
    "Système d'analyse de conformité propulsé par IA — Qwen 3:8B, LangGraph et ChromaDB. Routage intelligent entre départements RH, Finance et Opérations.",
  keywords: ["RAG", "compliance", "LangGraph", "Qwen", "AI", "hackathon"],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr" className={inter.variable}>
      <body className="antialiased min-h-screen bg-[#06080f] text-slate-200">
        {children}
      </body>
    </html>
  );
}
