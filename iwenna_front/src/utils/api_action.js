const TOKEN = "iwenna_token";
const listeners = new Set();

export const getToken = () => localStorage.getItem(TOKEN);
export const saveToken = (token) => localStorage.setItem(TOKEN, token);

export function logOut() {
  localStorage.removeItem(TOKEN);
  listeners.forEach((listener) => listener());
}

export function onLogOut(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

async function send(path, { method = "GET", body, signal } = {}) {
  const headers = {};
  if (getToken()) headers.Authorization = `Bearer ${getToken()}`;
  if (body) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers,
      signal,
      body: body && JSON.stringify(body),
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Iwenna is not running. Open it again with start.ps1.");
  }
  if ((response.status === 401 || response.status === 422) && getToken()) {
    const answer = await response.clone().json().catch(() => ({}));
    // The login ran out. The app's own form errors carry an `error` field instead.
    if (!answer.error) {
      logOut();
      throw new Error("Log in again.");
    }
  }
  return response;
}

export async function api(path, options) {
  const response = await send(path, options);
  const answer = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(answer.error?.message || "Something went wrong. Try again.");
    error.fields = answer.error?.fields || {};
    throw error;
  }
  return answer;
}

export async function download(path, name) {
  const response = await send(path);
  if (!response.ok) throw new Error("The file could not be made. Try again.");
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
