type ApiErrorBody = {
  error?: { code?: string; message?: string; details?: unknown };
};

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number | null,
    public readonly code: string,
    public readonly details?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type ApiRequestOptions = Omit<RequestInit, "body"> & { body?: unknown };

export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T | null> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "");
  if (!baseUrl) {
    throw new ApiError("API URL is not configured.", null, "configuration_error");
  }
  if (!path.startsWith("/") || path.startsWith("//")) {
    throw new ApiError("API path must start with a single slash.", null, "configuration_error");
  }

  const { body, headers, ...rest } = options;
  const requestHeaders = new Headers(headers);
  requestHeaders.set("Accept", "application/json");
  if (body !== undefined) requestHeaders.set("Content-Type", "application/json");

  let response: Response;
  try {
    response = await fetch(`${baseUrl}${path}`, {
      ...rest,
      headers: requestHeaders,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Network error. Please try again.", null, "network_error");
  }

  let raw: string;
  try {
    raw = await response.text();
  } catch {
    throw new ApiError("Network error. Please try again.", null, "network_error");
  }
  let data: unknown = null;
  if (raw) {
    try {
      data = JSON.parse(raw);
    } catch {
      if (response.ok) {
        throw new ApiError("Invalid server response.", response.status, "invalid_response");
      }
    }
  }

  if (!response.ok) {
    const error = (data as ApiErrorBody | null)?.error;
    const code = typeof error?.code === "string" ? error.code : "http_error";
    const message = typeof error?.message === "string"
      ? error.message
      : response.status >= 500 ? "Server error. Please try again." : `Request failed (${response.status}).`;
    throw new ApiError(message, response.status, code, error?.details);
  }

  return data as T | null;
}
