import type { Metadata } from "next";
import "./globals.css";
import Sidebar from "@/components/layout/Sidebar";
import Header from "@/components/layout/Header";
import ChatPanel from "@/components/chat/ChatPanel";

export const metadata: Metadata = {
  title: "QA Copilot – AI-Powered Testing Intelligence",
  description: "AI-powered test case generation, report analysis, and debugging platform using Groq LLaMA 3",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="app-layout">
          <Sidebar />
          <Header />
          <main className="main-content">
            {children}
          </main>
          <ChatPanel />
        </div>
      </body>
    </html>
  );
}
