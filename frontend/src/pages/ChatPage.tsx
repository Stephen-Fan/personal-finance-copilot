import { useState } from "react";

import { FormattedAssistantMessage } from "../components/FormattedAssistantMessage";
import { IdentityVerificationCard } from "../components/IdentityVerificationCard";
import { queryAgent } from "../lib/api";
import type { VerificationSession } from "../lib/identity";

type Message = {
  role: "user" | "assistant";
  content: string;
  toolOutputs?: any[];
};

type Props = {
  verification: VerificationSession | null;
  onVerified: (session: VerificationSession) => void;
  onCleared: () => void;
};

export function ChatPage({ verification, onVerified, onCleared }: Props) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("Summarize my latest subscriptions.");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!verification) {
      setError("Verify identity first to start an account-aware chat session.");
      return;
    }
    const nextUserMessage: Message = { role: "user", content: input };
    setMessages((current) => [...current, nextUserMessage]);
    setLoading(true);
    setError(null);
    try {
      const transcript = [...messages, nextUserMessage]
        .map((message) => `${message.role}: ${message.content}`)
        .join("\n");
      const result = await queryAgent({ query: transcript, verification_token: verification.verificationToken });
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: result.answer,
          toolOutputs: result.tool_outputs,
        },
      ]);
      setInput("");
    } catch (submitError) {
      const message = submitError instanceof Error ? submitError.message : "Chat request failed";
      if (message.includes("verification expired") || message.includes("invalid token")) {
        onCleared();
      }
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
      <section className="panel p-6">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal">Chat Session</p>
        <h2 className="section-title mt-3">Multi-turn demo with short-term context.</h2>
        {error ? <p className="mt-4 rounded-2xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}
        <div className="mt-6 space-y-3">
          {messages.length === 0 ? (
            <div className="rounded-3xl bg-sand p-5 text-sm text-slate/70">
              Start a conversation about spending, subscriptions, or bills. Each send includes the running transcript.
            </div>
          ) : (
            messages.map((message, index) => (
              <article
                key={`${message.role}-${index}`}
                className={[
                  "rounded-3xl p-4 text-sm leading-7",
                  message.role === "user" ? "bg-slate text-white" : "bg-white/80",
                ].join(" ")}
              >
                <p className="mb-2 text-xs font-semibold uppercase tracking-[0.25em] opacity-70">{message.role}</p>
                {message.role === "assistant" ? (
                  <FormattedAssistantMessage content={message.content} />
                ) : (
                  <p className="whitespace-pre-wrap">{message.content}</p>
                )}
                {message.toolOutputs?.length ? (
                  <details className="mt-3 rounded-2xl bg-sand/80 p-3 text-slate">
                    <summary className="cursor-pointer font-semibold">Tool outputs</summary>
                    <pre className="mt-3 overflow-x-auto whitespace-pre-wrap text-xs">
                      {JSON.stringify(message.toolOutputs, null, 2)}
                    </pre>
                  </details>
                ) : null}
              </article>
            ))
          )}
        </div>
      </section>
      <div className="space-y-6">
        <IdentityVerificationCard verification={verification} onVerified={onVerified} onCleared={onCleared} />
        <section className="panel p-6">
          <p className="text-sm font-semibold uppercase tracking-[0.3em] text-coral">Send Message</p>
          <form className="mt-6 space-y-4" onSubmit={handleSubmit}>
            <textarea className="field min-h-[240px] resize-y" value={input} onChange={(event) => setInput(event.target.value)} />
            <button className="rounded-full bg-teal px-5 py-3 text-sm font-semibold text-white transition hover:opacity-90" disabled={loading}>
              {loading ? "Thinking..." : "Send"}
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
