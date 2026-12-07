import { demoRequest } from './demo.js';

const base = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/+$/, '');
const sessionKey = 'fisconecta-session';
let session = readSession();
let pendingRefresh;

function readSession() {
  try {
    return JSON.parse(sessionStorage.getItem(sessionKey));
  } catch {
    return null;
  }
}

export function currentSession() {
  return session;
}

export function setSession(value) {
  session = value;
  if (value) sessionStorage.setItem(sessionKey, JSON.stringify(value));
  else sessionStorage.removeItem(sessionKey);
}

function formatErrors(value) {
  if (typeof value === 'string') return value;
  if (Array.isArray(value)) return value.map(formatErrors).filter(Boolean).join(' · ');
  if (!value || typeof value !== 'object') return '';
  if (value.fila !== undefined) return `Fila ${value.fila}: ${formatErrors(value.errores)}`;
  if (value.mensaje) return [value.mensaje, formatErrors(value.faltan)].filter(Boolean).join(' ');
  if (value.detail || value.detalle) return formatErrors(value.detail || value.detalle);
  return Object.entries(value)
    .filter(([key]) => key !== 'codigo' && key !== 'code')
    .map(([key, messages]) => `${key === 'non_field_errors' ? '' : key.replaceAll('_', ' ') + ': '}${formatErrors(messages)}`)
    .join(' · ');
}

export class ApiError extends Error {
  constructor(status, payload) {
    super(formatErrors(payload) || 'No se pudo completar la solicitud.');
    this.status = status;
    this.code = payload?.codigo || payload?.code;
  }
}

async function send(path, { method = 'GET', body, token, responseType } = {}) {
  const headers = { Accept: responseType === 'blob' ? '*/*' : 'application/json' };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined && !(body instanceof FormData)) headers['Content-Type'] = 'application/json';

  let response;
  try {
    response = await fetch(`${base}/${path.replace(/^\/+/, '')}`, {
      method,
      headers,
      body: body instanceof FormData ? body : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, 'No se pudo conectar con la API. Comprueba que el backend esté iniciado.');
  }

  if (response.ok && responseType === 'blob') return response.blob();
  if (response.status === 204) return undefined;
  const type = response.headers.get('content-type') || '';
  if (!type.includes('json')) {
    throw new ApiError(response.status, response.status >= 500 || response.ok
      ? 'La API no respondió correctamente. Comprueba la conexión con Django.'
      : `La API respondió con el estado ${response.status}.`);
  }
  const data = await response.json();
  if (!response.ok) throw new ApiError(response.status, data);
  return data;
}

async function accessAfterRefresh(original) {
  if (session && session.access !== original.access) return session.access;
  if (!pendingRefresh) {
    pendingRefresh = send('auth/token/refresh/', { method: 'POST', body: { refresh: original.refresh } })
      .then((tokens) => {
        if (session !== original) throw new ApiError(401, 'La sesión cambió.');
        setSession({ ...original, ...tokens });
        return tokens.access;
      })
      .catch((error) => {
        if (session === original && [400, 401, 403].includes(error.status)) {
          setSession(null);
          window.dispatchEvent(new Event('fisconecta-session-ended'));
        }
        throw error;
      })
      .finally(() => { pendingRefresh = undefined; });
  }
  return pendingRefresh;
}

export async function request(path, options = {}) {
  const original = session;
  if (original?.demo && !options.public) {
    return demoRequest(path, options, original.user, ApiError);
  }
  const token = options.public ? undefined : original?.access;
  try {
    return await send(path, { ...options, token });
  } catch (error) {
    if (error.status !== 401 || !token || !original.refresh || !session || session.user.id !== original.user.id) {
      throw error;
    }
    return send(path, { ...options, token: await accessAfterRefresh(original) });
  }
}

export async function signIn(email, password) {
  const tokens = await send('auth/token/', { method: 'POST', body: { email: email.trim(), password } });
  const user = await send('auth/me/', { token: tokens.access });
  setSession({ ...tokens, user });
  return user;
}

export function signInDemo(rol) {
  const admin = rol === 'administrador';
  const user = admin
    ? { id: 1, first_name: 'Mariana', last_name: 'Torres', email: 'coordinacion@demo.invalid', rol }
    : { id: 2, first_name: 'Valentina', last_name: 'Rojas', email: 'estudiante@demo.invalid', rol };
  setSession({ demo: true, user });
  return user;
}

export async function signOut() {
  const previous = session;
  setSession(null);
  if (previous?.refresh) {
    try {
      await send('auth/logout/', {
        method: 'POST', token: previous.access, body: { refresh: previous.refresh },
      });
    } catch {
      // The local session has already ended.
    }
  }
}

export function query(values) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(values)) {
    if (value !== '' && value !== undefined && value !== null) search.set(key, value);
  }
  return search.size ? `?${search}` : '';
}

export function rows(data) {
  return Array.isArray(data) ? data : data?.results ?? [];
}

export async function getAll(path) {
  let result = await request(path);
  const items = [...rows(result)];
  for (let page = 2; result?.next; page += 1) {
    const separator = path.includes('?') ? '&' : '?';
    result = await request(`${path}${separator}page=${page}`);
    items.push(...rows(result));
  }
  return items;
}

export function safeUrl(value) {
  if (!value) return undefined;
  try {
    const url = new URL(value, /^https?:/i.test(base) ? new URL(base).origin : location.origin);
    return ['http:', 'https:'].includes(url.protocol) ? url.href : undefined;
  } catch {
    return undefined;
  }
}

export function privateUploadPath(url) {
  const api = new URL(`${base}/`, location.origin);
  const file = new URL(url);
  if (file.origin === api.origin && file.pathname.startsWith(`${api.pathname}archivos/`)) {
    return file.pathname.slice(api.pathname.length);
  }
  return null;
}
