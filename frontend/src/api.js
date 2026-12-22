const transientStatuses = new Set([408, 429, 502, 503, 504]);

function pause(ms, signal) {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) return reject(signal.reason);
    const onAbort = () => {
      clearTimeout(timer);
      reject(signal.reason);
    };
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve();
    }, ms);
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}

// Only use for idempotent GET requests; never automatically replay submissions.
export async function fetchWhenReady(
  url,
  { signal, budgetMs = 120000, attemptTimeoutMs = 25000, delayMs = 1500 } = {},
) {
  const deadline = Date.now() + budgetMs;
  let delay = delayMs;
  let lastError;

  while (Date.now() < deadline) {
    signal?.throwIfAborted();
    const request = new AbortController();
    const relayAbort = () => request.abort(signal.reason);
    signal?.addEventListener("abort", relayAbort, { once: true });
    const timer = setTimeout(
      () => request.abort(),
      Math.min(attemptTimeoutMs, Math.max(1, deadline - Date.now())),
    );

    try {
      const response = await fetch(url, { signal: request.signal });
      const contentType = response.headers.get("content-type") || "";
      const startupPage = response.ok && !contentType.includes("json");
      if (!transientStatuses.has(response.status) && !startupPage) {
        return response;
      }
      lastError = new Error(startupPage
        ? "Backend is still starting"
        : "Backend returned HTTP " + response.status);
      await response.body?.cancel().catch(() => {});
    } catch (error) {
      if (signal?.aborted) throw signal.reason;
      lastError = error;
    } finally {
      clearTimeout(timer);
      signal?.removeEventListener("abort", relayAbort);
    }

    const remaining = deadline - Date.now();
    if (remaining <= 0) break;
    await pause(Math.min(delay, remaining), signal);
    delay = Math.min(delay * 2, 10000);
  }

  signal?.throwIfAborted();
  throw new Error("Backend did not become ready within the retry window. " +
    (lastError?.message || "Please retry."));
}
