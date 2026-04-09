import { useState } from "react";
import { NavLink, Route, Routes } from "react-router-dom";

import { clearVerificationSession, loadVerificationSession, saveVerificationSession, type VerificationSession } from "./lib/identity";
import { ChatPage } from "./pages/ChatPage";
import { DashboardPage } from "./pages/DashboardPage";
import { QueryPage } from "./pages/QueryPage";

const links = [
  { to: "/", label: "Query" },
  { to: "/chat", label: "Chat" },
  { to: "/dashboard", label: "Dashboard" },
];

export default function App() {
  const [verification, setVerification] = useState<VerificationSession | null>(() => loadVerificationSession());

  function handleVerified(session: VerificationSession) {
    saveVerificationSession(session);
    setVerification(session);
  }

  function handleCleared() {
    clearVerificationSession();
    setVerification(null);
  }

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top_left,_rgba(255,255,255,0.92),_rgba(244,239,231,0.95)_40%,_rgba(224,242,241,0.78)_100%)] text-ink">
      <div className="mx-auto flex min-h-screen w-full max-w-7xl flex-col px-4 py-6 sm:px-6 lg:px-8">
        <header className="mb-6 rounded-[2rem] border border-white/70 bg-white/80 p-5 shadow-panel backdrop-blur">
          <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-3xl">
              <p className="font-display text-sm uppercase tracking-[0.35em] text-coral">
                Personal Finance Copilot
              </p>
              <h1 className="mt-3 font-display text-4xl font-bold leading-tight text-slate sm:text-5xl">
                Tool orchestration, layered memory, and multimodal finance support.
              </h1>
              <p className="mt-3 max-w-2xl text-sm text-slate/80 sm:text-base">
                Ask about spending, subscriptions, upcoming bills, or upload a receipt and inspect
                the exact tool outputs that grounded the answer.
              </p>
            </div>
            <div className="flex w-full flex-col gap-3">
              <span
                className={[
                  "ml-auto rounded-full px-4 py-2 text-sm font-semibold whitespace-nowrap",
                  verification ? "bg-teal text-white" : "border border-slate/15 bg-white text-slate/70",
                ].join(" ")}
              >
                {verification ? `Verified: ${verification.identity.user_code}` : "Not Verified"}
              </span>
              <nav className="ml-auto flex flex-nowrap items-center gap-3 overflow-x-auto pb-1">
                {links.map((link) => (
                  <NavLink
                    key={link.to}
                    to={link.to}
                    end={link.to === "/"}
                    className={({ isActive }) =>
                      [
                        "shrink-0 rounded-full px-4 py-2 text-sm font-semibold whitespace-nowrap transition",
                        isActive
                          ? "bg-slate text-white"
                          : "border border-slate/15 bg-sand text-slate hover:border-coral hover:text-coral",
                      ].join(" ")
                    }
                  >
                    {link.label}
                  </NavLink>
                ))}
              </nav>
            </div>
          </div>
        </header>

        <Routes>
          <Route
            path="/"
            element={<QueryPage verification={verification} onVerified={handleVerified} onCleared={handleCleared} />}
          />
          <Route
            path="/chat"
            element={<ChatPage verification={verification} onVerified={handleVerified} onCleared={handleCleared} />}
          />
          <Route path="/dashboard" element={<DashboardPage />} />
        </Routes>
      </div>
    </div>
  );
}
