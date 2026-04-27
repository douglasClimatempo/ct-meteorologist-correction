const FALLBACK_API_BASE_URL = "http://localhost:8000";
const FORECAST_BATCH_PATH = "/api/v1/weather/capitals";
const FORECAST_RETRY_ATTEMPTS = 4;
const FORECAST_RETRY_DELAY_MS = 350;

export function getApiBaseUrl(): string {
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? process.env.FRONTEND_API_BASE_URL ?? FALLBACK_API_BASE_URL;
}

function wait(ms: number): Promise<void> {
  return new Promise((resolve) => {
    setTimeout(resolve, ms);
  });
}

async function buildApiError(response: Response): Promise<Error> {
  const fallbackMessage = `Status ${response.status}`;
  const contentType = response.headers.get("content-type") ?? "";

  if (contentType.includes("application/json")) {
    try {
      const payload = (await response.json()) as { detail?: unknown; message?: unknown };
      const detail =
        typeof payload.detail === "string" ? payload.detail : typeof payload.message === "string" ? payload.message : null;

      if (detail) {
        return new Error(`Status ${response.status}: ${detail}`);
      }
    } catch {
      // Ignore malformed JSON and fall back to text/status handling below.
    }
  }

  try {
    const text = (await response.text()).trim();
    if (text) {
      return new Error(`Status ${response.status}: ${text}`);
    }
  } catch {
    // Ignore body read issues and fall back to status only.
  }

  return new Error(fallbackMessage);
}

export async function fetchApiJson<T>(path: string): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    cache: "no-store"
  });

  if (!response.ok) {
    throw await buildApiError(response);
  }

  return (await response.json()) as T;
}

export async function postApiJson<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(body),
    cache: "no-store"
  });

  if (!response.ok) {
    throw await buildApiError(response);
  }

  return (await response.json()) as T;
}

export async function fetchForecastBatchWithRetry<T>(): Promise<T> {
  let lastError: Error | null = null;

  for (let attempt = 1; attempt <= FORECAST_RETRY_ATTEMPTS; attempt += 1) {
    try {
      return await fetchApiJson<T>(FORECAST_BATCH_PATH);
    } catch (error) {
      lastError = error instanceof Error ? error : new Error("Unknown error");

      if (attempt < FORECAST_RETRY_ATTEMPTS) {
        await wait(FORECAST_RETRY_DELAY_MS);
      }
    }
  }

  throw lastError ?? new Error("Unknown error");
}
