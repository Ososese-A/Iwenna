import { useState } from "react";

import Updates from "../components/Updates";
import { api } from "../utils/api_action";
import { gigabytes } from "../utils/format_action";
import { useLoad, useRepeat } from "../utils/use_load";

const BUSY = ["downloading", "checking"];

export default function Settings() {
  const { answer, error, load, setAnswer } = useLoad("/settings");
  const [notice, setNotice] = useState({ text: "", bad: false });
  const [testing, setTesting] = useState(false);
  const settings = answer?.data;
  const downloading = Boolean(settings?.models.some((model) => BUSY.includes(model.status)));
  useRepeat(load, downloading, 1500);

  async function act(path, options) {
    setNotice({ text: "", bad: false });
    try {
      setAnswer(await api(path, options));
    } catch (failure) {
      setNotice({ text: failure.message, bad: true });
    }
  }

  async function testEmail() {
    setTesting(true);
    setNotice({ text: "", bad: false });
    try {
      await api("/settings/test-email", { method: "POST" });
      setNotice({ text: `Sent. Look in ${settings.digest_to}.`, bad: false });
    } catch (failure) {
      setNotice({ text: failure.message, bad: true });
    }
    setTesting(false);
  }

  if (!settings) {
    return (
      <section className="page">
        <h1>Settings</h1>
        <p className={error ? "problem" : "muted"}>{error || "Loading…"}</p>
      </section>
    );
  }

  return (
    <section className="page">
      <h1>Settings</h1>
      {(error || notice.text) && (
        <p className={error || notice.bad ? "problem" : "good"} role="alert">
          {error || notice.text}
        </p>
      )}

      <Updates />

      <h2>AI model</h2>
      <p>
        The AI runs on this computer. Download one model or both, then choose the one to use. A
        change counts from the next update.
      </p>
      {!settings.engine_ready && (
        <p className="problem">The AI engine is not installed. Run setup.ps1 again.</p>
      )}
      <div className="models">
        {settings.models.map((model) => (
          <Model
            key={model.key}
            model={model}
            chosen={settings.model === model.key}
            onUse={() => act("/settings", { method: "PATCH", body: { model: model.key } })}
            onDownload={() => act(`/models/${model.key}/download`, { method: "POST" })}
            onPause={() => act(`/models/${model.key}/download`, { method: "DELETE" })}
            onRemove={() => act(`/models/${model.key}`, { method: "DELETE" })}
          />
        ))}
      </div>

      <h2>Daily email</h2>
      {settings.mail_ready ? (
        <>
          <label className="check">
            <input
              type="checkbox"
              checked={settings.digest_enabled}
              onChange={(event) =>
                act("/settings", {
                  method: "PATCH",
                  body: { digest_enabled: event.target.checked },
                })
              }
            />
            Send what to do today to {settings.digest_to} after each update
          </label>
          <button type="button" onClick={testEmail} disabled={testing}>
            {testing ? "Sending…" : "Send a test email"}
          </button>
        </>
      ) : (
        <p>
          The email is off. Fill in MAIL_USERNAME and MAIL_PASSWORD in the .env file, then start
          Iwenna again. The README shows how to get the password.
        </p>
      )}
    </section>
  );
}

function Model({ model, chosen, onUse, onDownload, onPause, onRemove }) {
  const [asking, setAsking] = useState(false);
  const { status } = model;
  const percent = Math.floor((model.bytes_done / model.bytes) * 100);

  return (
    <article className={chosen ? "model chosen" : "model"}>
      <h3>
        {model.label}
        {chosen && <span className="mark">Chosen</span>}
      </h3>
      <p>{model.about}</p>
      {status === "downloading" && (
        <>
          <progress aria-label={`${model.label} download`} value={percent} max={100} />
          <p className="muted">
            {gigabytes(model.bytes_done)} of {gigabytes(model.bytes)}
          </p>
        </>
      )}
      {status === "checking" && <p className="muted">Checking the file…</p>}
      {status === "paused" && <p className="muted">Paused at {percent}%</p>}
      {status === "ready" && <p className="muted">Downloaded, {gigabytes(model.bytes)}</p>}
      {model.error && <p className="problem">{model.error}</p>}
      <div className="model_buttons">
        {!chosen && (
          <button type="button" onClick={onUse}>
            Use this model
          </button>
        )}
        {["missing", "paused", "failed"].includes(status) && (
          <button type="button" className="main" onClick={onDownload}>
            {model.bytes_done ? "Carry on" : `Download ${gigabytes(model.bytes)}`}
          </button>
        )}
        {status === "downloading" && (
          <button type="button" onClick={onPause}>
            Pause
          </button>
        )}
        {!BUSY.includes(status) && model.bytes_done > 0 && !asking && (
          <button type="button" className="quiet" onClick={() => setAsking(true)}>
            Remove
          </button>
        )}
        {asking && (
          <>
            <button
              type="button"
              className="danger"
              onClick={() => {
                setAsking(false);
                onRemove();
              }}
            >
              Remove the file
            </button>
            <button type="button" className="quiet" onClick={() => setAsking(false)}>
              Keep it
            </button>
          </>
        )}
      </div>
    </article>
  );
}
