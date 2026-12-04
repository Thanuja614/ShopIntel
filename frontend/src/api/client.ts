const API_BASE = "/api/v1";

export function getStoredToken(): string | null {
  return localStorage.getItem("shopintel_access_token");
}

export function setStoredTokens(access: string, refresh?: string): void {
  localStorage.setItem("shopintel_access_token", access);
  if (refresh) {
    localStorage.setItem("shopintel_refresh_token", refresh);
  }
}

export function clearStoredTokens(): void {
  localStorage.removeItem("shopintel_access_token");
  localStorage.removeItem("shopintel_refresh_token");
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      message = errBody?.error?.message || errBody?.detail || message;
    } catch {
      // ignore non-JSON errors
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export async function downloadProtectedFile(url: string, filename: string): Promise<void> {
  const token = getStoredToken();
  const res = await fetch(url, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    throw new Error("Download failed");
  }
  const blob = await res.blob();
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(objectUrl);
}

