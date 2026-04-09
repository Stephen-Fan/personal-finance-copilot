import { useState } from "react";

import { FormattedAssistantMessage } from "../components/FormattedAssistantMessage";
import { IdentityVerificationCard } from "../components/IdentityVerificationCard";
import { queryAgent } from "../lib/api";
import type { VerificationSession } from "../lib/identity";

const prompts = [
  "How much did I spend on dining last month?",
  "Show my largest expenses this week.",
  "Do I have recurring subscriptions?",
  "Summarize my March spending.",
  "Read this receipt and categorize it.",
];

async function fileToBase64(file: File): Promise<string> {
  const buffer = await file.arrayBuffer();
  let binary = "";
  new Uint8Array(buffer).forEach((byte) => {
    binary += String.fromCharCode(byte);
  });
  return btoa(binary);
}

type Props = {
  verification: VerificationSession | null;
  onVerified: (session: VerificationSession) => void;
  onCleared: () => void;
};

export function QueryPage({ verification, onVerified, onCleared }: Props) {
  const [query, setQuery] = useState(prompts[0]);
  const [voice, setVoice] = useState("alloy");
  const [enableSpeech, setEnableSpeech] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!verification) {
      setError("Verify identity first to run account-specific finance queries.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const payload = {
        query,
        verification_token: verification.verificationToken,
        enable_speech: enableSpeech,
        speech_voice: voice,
        speech_format: "mp3",
        images: file
          ? [
              {
                image_base64: await fileToBase64(file),
                mime_type: file.type || "image/png",
              },
            ]
          : [],
      };
      setResult(await queryAgent(payload));
    } catch (submitError) {
      const message = submitError instanceof Error ? submitError.message : "Query failed";
      if (message.includes("verification expired") || message.includes("invalid token")) {
        onCleared();
      }
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
      <section className="panel p-6">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal">Query Console</p>
        <h2 className="section-title mt-3">Single-turn finance questions with image upload.</h2>
        <div className="mt-6">
          <IdentityVerificationCard verification={verification} onVerified={onVerified} onCleared={onCleared} />
        </div>
        <form className="mt-6 space-y-4" onSubmit={handleSubmit}>
          <textarea
            className="field min-h-[180px] resize-y"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
          <div className="grid gap-4 md:grid-cols-[1fr_220px_160px]">
            <label className="panel flex items-center justify-between gap-3 p-4">
              <span className="text-sm font-medium">Receipt or statement image</span>
              <input type="file" accept="image/*" onChange={(event) => setFile(event.target.files?.[0] ?? null)} />
            </label>
            <label className="panel flex items-center justify-between gap-3 p-4">
              <span className="text-sm font-medium">Voice summary</span>
              <input type="checkbox" checked={enableSpeech} onChange={(event) => setEnableSpeech(event.target.checked)} />
            </label>
            <select className="field" value={voice} onChange={(event) => setVoice(event.target.value)}>
              <option value="alloy">alloy</option>
              <option value="echo">echo</option>
              <option value="fable">fable</option>
              <option value="onyx">onyx</option>
              <option value="nova">nova</option>
              <option value="shimmer">shimmer</option>
            </select>
          </div>
          <div className="flex flex-wrap gap-2">
            {prompts.map((prompt) => (
              <button key={prompt} type="button" className="chip" onClick={() => setQuery(prompt)}>
                {prompt}
              </button>
            ))}
          </div>
          <button className="rounded-full bg-coral px-5 py-3 text-sm font-semibold text-white transition hover:opacity-90" disabled={loading}>
            {loading ? "Running..." : "Run Query"}
          </button>
        </form>
      </section>

      <section className="space-y-6">
        <article className="panel p-6">
          <p className="text-sm font-semibold uppercase tracking-[0.3em] text-coral">Answer</p>
          <div className="mt-4 rounded-3xl bg-sand p-4 text-sm leading-7 text-slate">
            {error ? (
              <span className="text-red-600">{error}</span>
            ) : result?.answer ? (
              <FormattedAssistantMessage content={result.answer} />
            ) : (
              "Submit a question to inspect the grounded answer."
            )}
          </div>
          {result?.speech_download_url ? (
            <audio className="mt-4 w-full" controls src={result.speech_download_url} />
          ) : null}
        </article>
        <article className="panel p-6">
          <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal">Tool Outputs</p>
          <div className="mt-4 space-y-3">
            {(result?.tool_outputs ?? []).map((tool: any) => (
              <details key={`${tool.tool_name}-${JSON.stringify(tool.arguments)}`} className="rounded-3xl bg-sand p-4">
                <summary className="cursor-pointer font-semibold text-slate">{tool.tool_name}</summary>
                <pre className="mt-3 overflow-x-auto whitespace-pre-wrap text-xs text-slate/80">
                  {JSON.stringify(tool.result, null, 2)}
                </pre>
              </details>
            ))}
            {!result?.tool_outputs?.length ? <p className="text-sm text-slate/70">Tool calls will appear here after the agent runs.</p> : null}
          </div>
        </article>
      </section>
    </div>
  );
}
