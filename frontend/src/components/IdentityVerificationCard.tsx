import { useState } from "react";

import { verifyIdentity } from "../lib/api";
import type { VerificationSession } from "../lib/identity";

type Props = {
  verification: VerificationSession | null;
  onVerified: (session: VerificationSession) => void;
  onCleared: () => void;
};

export function IdentityVerificationCard({ verification, onVerified, onCleared }: Props) {
  const [userCode, setUserCode] = useState("U0001");
  const [email, setEmail] = useState("alex.chen@example.com");
  const [phone, setPhone] = useState("");
  const [accountLast4, setAccountLast4] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleVerify(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const response = await verifyIdentity({
        user_code: userCode.trim(),
        email: email.trim() || undefined,
        phone: phone.trim() || undefined,
        account_last4: accountLast4.trim() || undefined,
      });
      if (!response.verified || !response.verification_token || !response.identity) {
        setError(response.reason || "Identity verification failed");
        return;
      }
      onVerified({
        verificationToken: response.verification_token,
        identity: response.identity,
      });
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Identity verification failed");
    } finally {
      setLoading(false);
    }
  }

  if (verification) {
    const expiry = new Date(verification.identity.expires_at).toLocaleString();
    return (
      <article className="panel p-6">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal">Identity Verified</p>
        <h3 className="mt-3 font-display text-2xl font-semibold text-slate">{verification.identity.full_name}</h3>
        <div className="mt-4 space-y-2 text-sm text-slate/80">
          <p>User code: <span className="font-semibold text-slate">{verification.identity.user_code}</span></p>
          <p>Method: <span className="font-semibold text-slate">{verification.identity.verification_method}</span></p>
          {verification.identity.email_masked ? <p>Email: {verification.identity.email_masked}</p> : null}
          {verification.identity.phone_masked ? <p>Phone: {verification.identity.phone_masked}</p> : null}
          <p>Expires: {expiry}</p>
        </div>
        <button
          type="button"
          className="mt-5 rounded-full border border-slate/15 bg-sand px-4 py-2 text-sm font-semibold text-slate transition hover:border-coral hover:text-coral"
          onClick={onCleared}
        >
          Clear Verification
        </button>
      </article>
    );
  }

  return (
    <article className="panel p-6">
      <p className="text-sm font-semibold uppercase tracking-[0.3em] text-coral">Verify Identity</p>
      <h3 className="mt-3 font-display text-2xl font-semibold text-slate">Unlock account-specific answers.</h3>
      <p className="mt-3 text-sm leading-7 text-slate/75">
        Enter your demo user code and one matching credential. The app will issue a short-lived verification token for chat and query requests.
      </p>
      <form className="mt-5 space-y-4" onSubmit={handleVerify}>
        <input className="field" placeholder="User code" value={userCode} onChange={(event) => setUserCode(event.target.value)} />
        <input className="field" placeholder="Email" value={email} onChange={(event) => setEmail(event.target.value)} />
        <input className="field" placeholder="Phone" value={phone} onChange={(event) => setPhone(event.target.value)} />
        <input
          className="field"
          placeholder="Account last 4"
          value={accountLast4}
          maxLength={4}
          onChange={(event) => setAccountLast4(event.target.value.replace(/\D/g, "").slice(0, 4))}
        />
        {error ? <p className="text-sm text-red-600">{error}</p> : null}
        <p className="text-xs leading-6 text-slate/65">
          Demo shortcut: <span className="font-semibold text-slate">U0001</span> with <span className="font-semibold text-slate">alex.chen@example.com</span> or <span className="font-semibold text-slate">1024</span>.
        </p>
        <button className="rounded-full bg-teal px-5 py-3 text-sm font-semibold text-white transition hover:opacity-90" disabled={loading}>
          {loading ? "Verifying..." : "Verify Identity"}
        </button>
      </form>
    </article>
  );
}
