import { useState } from "react";

import { api } from "../utils/api_action";
import { dateTime, minutesBetween } from "../utils/format_action";
import { useLoad, useRepeat } from "../utils/use_load";

const STATUS = {
  running: "Running",
  finished: "Finished",
  finished_with_problems: "Finished with problems",
  failed: "Failed",
};
const EMAIL = { sent: "Email sent", failed: "The email did not leave", off: "Email is off" };

export default function Updates() {
  const { answer, error, load } = useLoad("/runs");
  const [waiting, setWaiting] = useState(null);
  const [problem, setProblem] = useState("");
  const runs = answer?.data || [];
  const running = Boolean(answer?.meta.running);
  // The new run takes a few seconds to show up after the button is pressed.
  const starting = waiting !== null && runs[0]?.id === waiting.before && Date.now() < waiting.until;
  useRepeat(load, running || starting);

  async function start() {
    setProblem("");
    setWaiting({ before: runs[0]?.id, until: Date.now() + 30000 });
    try {
      await api("/runs", { method: "POST" });
    } catch (failure) {
      setWaiting(null);
      setProblem(failure.message);
    }
    load();
  }

  return (
    <>
      <h2>Look for new leads</h2>
      <p>
        Iwenna looks for new companies and jobs, and the AI reads them. This can take up to an hour.
        You can close this page while it works.
      </p>
      <button
        type="button"
        className="main"
        onClick={start}
        disabled={!answer || running || starting}
      >
        {running ? "Working on it" : starting ? "Starting…" : "Look now"}
      </button>
      {(error || problem) && (
        <p className="problem" role="alert">
          {error || problem}
        </p>
      )}
      {runs.length > 0 && <Run run={runs[0]} />}
      {runs.length > 1 && (
        <details className="details">
          <summary>Earlier updates</summary>
          {runs.slice(1).map((run) => (
            <Run key={run.id} run={run} />
          ))}
        </details>
      )}
    </>
  );
}

function Run({ run }) {
  const live = run.status === "running";
  return (
    <article className="run">
      <h3>
        {dateTime(run.started_at)}
        <span className={`run_status ${run.status}`}>{STATUS[run.status]}</span>
      </h3>
      {live && (
        <>
          <p role="status">
            {run.step}
            {run.reads_total > 0 && `: ${run.reads_done} of ${run.reads_total}`}
          </p>
          {run.reads_total > 0 && (
            <progress aria-label="Leads read" value={run.reads_done} max={run.reads_total} />
          )}
        </>
      )}
      <ul>
        {run.sources.map((source) => (
          <li key={source.name} className={source.status === "failed" ? "problem" : undefined}>
            {source.status === "failed"
              ? `${source.label} failed: ${source.error}`
              : `${source.label}: ${source.new} new`}
          </li>
        ))}
        {!live && run.reads_total > 0 && (
          <li>
            The AI read {run.reads_done} of {run.reads_total} leads, with the {run.model} model
          </li>
        )}
        {run.problems.map((text) => (
          <li key={text} className="problem">
            {text}
          </li>
        ))}
        {run.digest && (
          <li className={run.digest === "failed" ? "problem" : undefined}>{EMAIL[run.digest]}</li>
        )}
      </ul>
      {!live && run.finished_at && (
        <p className="muted">Took {minutesBetween(run.started_at, run.finished_at)}</p>
      )}
    </article>
  );
}
