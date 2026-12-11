/** Bounded requests and safe, actionable errors. Never retries paid actions. */
export class ApiError extends Error {
  requestId?: string;
  workspaceRequired = false;
  retryAfter?: number;
}

export async function requestJson(path: string, method = "GET", body?: unknown, token = "", timeoutMs = 45000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch("/api" + path, {
      method, signal: controller.signal,
      headers: { "Content-Type": "application/json", ...(token ? { Authorization: "Bearer " + token } : {}) },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const fail = (message: string) => {
      const error = new ApiError(message);
      error.requestId = response.headers.get("X-Request-ID") || undefined;
      error.workspaceRequired = response.headers.get("X-Workspace-Required") === "1";
      return error;
    };
    let data: any;
    try { data = await response.json(); }
    catch (error) {
      if (controller.signal.aborted) throw error;
      throw fail("The service returned an unexpected response. Please try again.");
    }
    if (!response.ok) {
      if (response.status === 429) {
        const value = response.headers.get("Retry-After") || "";
        const seconds = /^\d+$/.test(value) ? Math.min(Number(value), 86400) : undefined;
        const error = fail(seconds ? `Too many requests. Please try again in ${seconds} seconds.` : "Too many requests. Please wait before trying again.");
        error.retryAfter = seconds;
        throw error;
      }
      if (response.status === 422 && !path.endsWith("/assist"))
        throw fail("Please check the required fields and use valid numbers.");
      throw fail(typeof data?.detail === "string" ? data.detail : "We could not complete that action. Please try again.");
    }
    return data;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(controller.signal.aborted
      ? "The request timed out. Please try again."
      : "Connection interrupted. Please check your connection and try again.");
  } finally { clearTimeout(timer); }
}
