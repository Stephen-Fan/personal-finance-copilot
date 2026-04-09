export type AgentQueryPayload = {
  query: string;
  images?: Array<{
    image_url?: string | null;
    image_base64?: string | null;
    mime_type: string;
  }>;
  verification_token?: string;
  debug_planner?: boolean;
  enable_speech?: boolean;
  speech_voice?: string;
  speech_format?: string;
};

export type VerifyIdentityPayload = {
  user_code: string;
  email?: string;
  phone?: string;
  account_last4?: string;
};

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }
  return (await response.json()) as T;
}

export function queryAgent(payload: AgentQueryPayload): Promise<any> {
  return request("/api/agent/query", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function verifyIdentity(payload: VerifyIdentityPayload): Promise<any> {
  return request("/api/auth/verify-identity", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchAccounts(): Promise<any[]> {
  return request<any[]>("/api/accounts");
}

export function fetchTransactions(limit = 10): Promise<any[]> {
  return request<any[]>(`/api/transactions?limit=${limit}`);
}

export function fetchProfile(userId: number): Promise<any> {
  return request<any>(`/api/memory/profile?user_id=${userId}`);
}
