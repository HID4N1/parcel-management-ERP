type ApiErrorBody = { error?: { code?: string; message?: string; details?: unknown } };

export class ApiError extends Error {
  constructor(message: string, public readonly status: number | null, public readonly code: string, public readonly details?: unknown) {
    super(message);
    this.name = "ApiError";
  }
}

const ROOT = "/api/v1";
const REQUEST_TIMEOUT_MS = 10000;
let refreshPromise: Promise<boolean> | null = null;
let sessionExpired: (() => void) | null = null;
export function onSessionExpired(callback: () => void) { sessionExpired = callback; }

function cookie(name: string): string | undefined {
  return document.cookie.split("; ").find(value => value.startsWith(`${name}=`))?.split("=")[1];
}

async function csrf(signal: AbortSignal) {
  if (!cookie("csrftoken")) await fetch(`${ROOT}/auth/csrf/`, { credentials: "same-origin", signal });
}

async function send(path: string, options: RequestInit & { signal: AbortSignal; body?: string }) {
  const method = (options.method || "GET").toUpperCase();
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) await csrf(options.signal);
  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");
  if (options.body) headers.set("Content-Type", "application/json");
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) headers.set("X-CSRFToken", decodeURIComponent(cookie("csrftoken") || ""));
  return fetch(`${ROOT}${path}`, { ...options, headers, credentials: "same-origin", cache: "no-store" });
}

async function refresh(signal: AbortSignal) {
  try {
    const response = await send("/auth/refresh/", { method: "POST", signal });
    if (response.status === 403) {
      const data = await response.json() as ApiErrorBody;
      if (data.error?.code === "agency_inactive") throw new ApiError(data.error.message || "Agence désactivée.", 403, "agency_inactive");
    }
    return response.ok;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    return false;
  }
}

export async function apiRequest<T>(path: string, options: Omit<RequestInit, "body"> & { body?: unknown } = {}): Promise<T> {
  if (!path.startsWith("/") || path.startsWith("//")) throw new ApiError("Chemin API invalide.", null, "configuration_error");
  const { body, ...rest } = options;
  const signal = rest.signal
    ? AbortSignal.any([rest.signal, AbortSignal.timeout(REQUEST_TIMEOUT_MS)])
    : AbortSignal.timeout(REQUEST_TIMEOUT_MS);
  const request = { ...rest, signal, body: body === undefined ? undefined : JSON.stringify(body) };
  let response: Response;
  try {
    response = await send(path, request);
    if (response.status === 401 && !path.startsWith("/auth/login/") && !path.startsWith("/auth/refresh/")) {
      refreshPromise ||= refresh(signal).finally(() => { refreshPromise = null; });
      if (await refreshPromise) {
        response = await send(path, request);
        if (response.status === 401 && path !== "/auth/me/") sessionExpired?.();
      }
      else if (path !== "/auth/me/") { sessionExpired?.(); }
    }
  } catch (error) { if (error instanceof ApiError) throw error; throw new ApiError("Erreur réseau. Réessayez.", null, "network_error"); }
  if (response.status === 204) return undefined as T;
  let data: unknown;
  try { data = await response.json(); } catch { data = null; }
  if (!response.ok) {
    const error = (data as ApiErrorBody | null)?.error;
    throw new ApiError(error?.message || `Erreur (${response.status}).`, response.status, error?.code || "http_error", error?.details);
  }
  return data as T;
}


/** Cookie authentication, CSRF and one refresh are shared with ordinary API requests. */
export async function apiUpload<T>(path: string, file: File, progress: (percent: number) => void): Promise<T> {
  await apiRequest("/auth/me/");
  await csrf(AbortSignal.timeout(REQUEST_TIMEOUT_MS));
  const upload = () => new Promise<T>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${ROOT}${path}`);
    xhr.timeout = 60000;
    xhr.setRequestHeader("X-CSRFToken", decodeURIComponent(cookie("csrftoken") || ""));
    xhr.upload.onprogress = event => { if (event.lengthComputable) progress(Math.round(event.loaded * 100 / event.total)); };
    xhr.onerror = xhr.ontimeout = () => reject(new ApiError("Dépôt interrompu. Réessayez.", null, "network_error"));
    xhr.onload = () => {
      let data;
      try { data = JSON.parse(xhr.responseText); } catch { reject(new ApiError("Réponse de dépôt invalide.", xhr.status, "upload_error")); return; }
      if (xhr.status >= 200 && xhr.status < 300) resolve(data as T);
      else reject(new ApiError(data.error?.message || "Dépôt refusé.", xhr.status, data.error?.code || "upload_error", data.error?.details));
    };
    const body = new FormData(); body.append("file", file); xhr.send(body);
  });
  try { return await upload(); }
  catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      await apiRequest("/auth/me/");
      return upload();
    }
    throw error;
  }
}
