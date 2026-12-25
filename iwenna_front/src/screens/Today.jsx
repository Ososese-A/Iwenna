import { Link } from "react-router-dom";

import Lead_Card from "../components/Lead_Card";
import { useLoad, useRepeat } from "../utils/use_load";

const SECTIONS = [
  ["talking", "Keep these going", "They replied. Open one to see what to ask and what to show.", "Continue"],
  ["follow_up", "No answer yet", "It has been a few days. Send a short follow-up.", "Follow up"],
  ["preparing", "Finish these applications", "The one that closes first is at the top.", "Continue"],
  [
    "companies",
    "Contact these companies",
    "Each one just won paid work. Umaemi can sell them something that makes that work easier.",
    "Start",
  ],
  [
    "tenders",
    "Jobs Umaemi could apply for",
    "These are still open. Most are large, so check who may apply first.",
    "Check",
  ],
];

export default function Today() {
  const { answer, error, load } = useLoad("/today");
  const today = answer?.data;
  useRepeat(load, Boolean(today?.running), 5000);

  if (!today) {
    return (
      <section className="page">
        <h1>Today</h1>
        <p className={error ? "problem" : "muted"} role={error ? "alert" : undefined}>
          {error || "Loading…"}
        </p>
      </section>
    );
  }

  const shown = SECTIONS.filter(([name]) => today[name].length > 0);
  const { contacted, talking, sent, won } = today.progress;
  const progress = [
    contacted && `${contacted} waiting for a reply`,
    talking && `${talking} talking`,
    sent && `${sent} ${sent === 1 ? "application" : "applications"} sent`,
    won && `${won} won`,
  ].filter(Boolean);

  return (
    <section className="page">
      <div>
        <h1>Today</h1>
        <p className="lead_in">
          {progress.length > 0
            ? `So far: ${progress.join(", ")}.`
            : "Pick one company below and send it a message. That is all you need to do today."}
        </p>
      </div>
      {today.running && (
        <p className="notice" role="status">
          Iwenna is looking for new leads now. They show up here when the AI has read them.
        </p>
      )}
      {!today.model_ready && (
        <p className="notice">
          Iwenna needs its AI before it can explain the leads. <Link to="/settings">Download it in Settings</Link>.
        </p>
      )}
      {shown.map(([name, title, text, action]) => (
        <section key={name} className="today_part" aria-label={title}>
          <h2>{title}</h2>
          <p>{text}</p>
          <ul className="lead_list">
            {today[name].map((lead) => (
              <Lead_Card key={lead.id} lead={lead} action={action} />
            ))}
          </ul>
        </section>
      ))}
      {shown.length === 0 && !today.running && today.model_ready && (
        <p className="empty">
          Nothing to do right now. <Link to="/settings">Look for new leads</Link>.
        </p>
      )}
      <p className="muted">
        New to this? <Link to="/how-it-works">See how it works</Link>.
      </p>
    </section>
  );
}
