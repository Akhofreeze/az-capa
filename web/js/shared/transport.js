const AUTH_REFRESH_INTERVAL_MS = 15 * 60 * 1000;
const AUTH_REFRESH_RETRY_MS = 30 * 1000;
let authRefreshEnabled = false;
let authRefreshDue = 0;
let authRefreshPending = null;
let authRefreshError = null;

function enableAuthRefresh() {
  authRefreshEnabled = true;
}

async function refreshAuthIfNeeded() {
  if (!authRefreshEnabled) return;
  if (authRefreshPending) return authRefreshPending;
  if (Date.now() < authRefreshDue) {
    if (authRefreshError) throw authRefreshError;
    return;
  }
  authRefreshPending = (async () => {
    try {
      const response = await fetch("/.auth/refresh", {
        method: "GET", credentials: "same-origin", cache: "no-store", redirect: "error",
      });
      if (!response.ok || response.redirected) {
        throw new Error(`HTTP ${response.status}`);
      }
      authRefreshError = null;
      authRefreshDue = Date.now() + AUTH_REFRESH_INTERVAL_MS;
    } catch (error) {
      authRefreshError = new Error(
        `Could not renew your session. Check your connection or sign in again. (${error.message})`,
      );
      authRefreshDue = Date.now() + AUTH_REFRESH_RETRY_MS;
      throw authRefreshError;
    } finally {
      authRefreshPending = null;
    }
  })();
  return authRefreshPending;
}

async function sendRequest(url, options) {
  options?.signal?.throwIfAborted();
  await refreshAuthIfNeeded();
  options?.signal?.throwIfAborted();
  return fetch(url, options);
}
