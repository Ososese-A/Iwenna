import { useState } from "react";

import { api, saveToken } from "../utils/api_action";
import { useLoad } from "../utils/use_load";

export default function Login({ onDone }) {
  const { answer, error, load } = useLoad("/auth/status");
  const [problem, setProblem] = useState({ message: "", fields: {} });
  const [sending, setSending] = useState(false);

  if (!answer) {
    return (
      <main className="login">
        <h1>Iwenna</h1>
        {error ? (
          <p className="problem" role="alert">
            {error}{" "}
            <button type="button" className="link" onClick={load}>
              Try again
            </button>
          </p>
        ) : (
          <p className="muted">Loading…</p>
        )}
      </main>
    );
  }

  const isNew = !answer.data.has_account;

  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSending(true);
    setProblem({ message: "", fields: {} });
    try {
      const path = isNew ? "/auth/sign-up" : "/auth/log-in";
      const body = { email: form.get("email"), password: form.get("password") };
      const { data } = await api(path, { method: "POST", body });
      saveToken(data.token);
      onDone();
    } catch (failure) {
      setProblem({ message: failure.message, fields: failure.fields || {} });
      setSending(false);
    }
  }

  return (
    <main className="login">
      <h1>Iwenna</h1>
      <p>{isNew ? "Make your login. It stays on this computer." : "Log in to see your leads."}</p>
      <form onSubmit={submit} noValidate>
        <label htmlFor="email">Email</label>
        <input id="email" name="email" type="email" autoComplete="username" required />
        {problem.fields.email && <p className="problem">{problem.fields.email}</p>}
        <label htmlFor="password">Password</label>
        <input
          id="password"
          name="password"
          type="password"
          autoComplete={isNew ? "new-password" : "current-password"}
          required
        />
        {problem.fields.password ? (
          <p className="problem">{problem.fields.password}</p>
        ) : (
          isNew && <p className="muted">At least 10 characters.</p>
        )}
        {problem.message && (
          <p className="problem" role="alert">
            {problem.message}
          </p>
        )}
        <button type="submit" className="main" disabled={sending}>
          {isNew ? "Make login" : "Log in"}
        </button>
      </form>
    </main>
  );
}
