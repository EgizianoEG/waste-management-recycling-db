const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
const TOKEN_KEY = 'wm_access_token';

export class ApiError extends Error {
  constructor(message, { status, code, details } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export function getToken() {
  return sessionStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) {
    sessionStorage.setItem(TOKEN_KEY, token);
  } else {
    sessionStorage.removeItem(TOKEN_KEY);
  }
}

export async function apiRequest(path, options = {}) {
  const headers = new Headers(options.headers || {});
  const token = getToken();

  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (options.body !== undefined && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }

  let response;
  try {
    response = await fetch(new URL(path, API_BASE_URL), {
      cache: 'no-store',
      ...options,
      headers,
      body: options.body instanceof FormData ? options.body : options.body,
    });
  } catch (error) {
    throw new ApiError('Could not reach the service. Check the API connection and retry.', {
      code: 'NETWORK_ERROR',
      details: error,
    });
  }

  if (response.status === 204) {
    return null;
  }

  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const error = payload?.error;
    const message = error?.message || `The request failed (${response.status}).`;
    if (response.status === 401 && !path.startsWith('/auth/login') && !path.startsWith('/auth/register')) {
      window.dispatchEvent(new CustomEvent('wm:session-expired'));
    }
    throw new ApiError(message, {
      status: response.status,
      code: error?.code,
      details: error?.details,
    });
  }

  return payload;
}

export function get(path, params) {
  const query = new URLSearchParams();
  Object.entries(params || {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      query.set(key, String(value));
    }
  });
  const suffix = query.size ? `?${query.toString()}` : '';
  return apiRequest(`${path}${suffix}`);
}

export function post(path, body) {
  return apiRequest(path, { method: 'POST', body: JSON.stringify(body) });
}

export function patch(path, body) {
  return apiRequest(path, { method: 'PATCH', body: JSON.stringify(body) });
}

export function remove(path) {
  return apiRequest(path, { method: 'DELETE' });
}
