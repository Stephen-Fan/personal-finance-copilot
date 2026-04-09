export type VerifiedIdentity = {
  user_id: number;
  user_code: string;
  full_name: string;
  email_masked?: string | null;
  phone_masked?: string | null;
  verification_method: string;
  expires_at: string;
};

export type VerificationSession = {
  verificationToken: string;
  identity: VerifiedIdentity;
};

const STORAGE_KEY = "finance-assistant-verification";

export function loadVerificationSession(): VerificationSession | null {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return null;
    }
    const parsed = JSON.parse(raw) as VerificationSession;
    if (new Date(parsed.identity.expires_at).getTime() <= Date.now()) {
      clearVerificationSession();
      return null;
    }
    return parsed;
  } catch {
    clearVerificationSession();
    return null;
  }
}

export function saveVerificationSession(session: VerificationSession): void {
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
}

export function clearVerificationSession(): void {
  window.localStorage.removeItem(STORAGE_KEY);
}
