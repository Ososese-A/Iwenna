import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../utils/api_action";
import { money, shortDate } from "../utils/format_action";
import { useLoad } from "../utils/use_load";
import Verdict_Buttons from "./Verdict_Buttons";

export default function Lead_Panel({ leadId, closeTo, linkTo, onChange }) {
  const { answer, error, load, setAnswer } = useLoad(`/leads/${leadId}`);
  const [saving, setSaving] = useState(false);
  const [problem, setProblem] = useState("");
  const heading = useRef(null);
  const lead = answer?.data;

  useEffect(() => {
    heading.current?.focus();
  }, [lead?.id]);

  async function save(body) {
    setSaving(true);
    setProblem("");
    try {
      setAnswer(await api(`/leads/${leadId}`, { method: "PATCH", body }));
      onChange();
    } catch (failure) {
      setProblem(failure.message);
    } finally {
      setSaving(false);
    }
  }

  if (!lead) {
    return (
      <aside className="panel" aria-busy={!error}>
        <Link to={closeTo} className="close">
          Close
        </Link>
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
      </aside>
    );
  }

  const isCompany = lead.kind === "company";
  const facts = [
    [isCompany ? "Where" : "Country", where(lead)],
    ["Buyer", !isCompany && lead.company],
    ["Type", lead.notice_type],
    ["Contract value", isCompany && lead.source_label === "World Bank" && money(lead.amount, lead.currency)],
    ["Project", lead.project],
    ["Date", shortDate(lead.signal_date)],
    [isCompany ? "Ends about" : "Closes", lead.source_label === "World Bank" && shortDate(lead.ends_at)],
    ["Reference", lead.reference],
  ].filter(([, value]) => value);

  return (
    <aside className="panel">
      <Link to={closeTo} className="close">
        Close
      </Link>
      <h2 ref={heading} tabIndex={-1}>
        {isCompany ? lead.company : lead.title}
      </h2>
      {isCompany && <p className="panel_title">{lead.title}</p>}
      <Verdict_Buttons
        verdict={lead.verdict}
        disabled={saving}
        onChoose={(verdict) => save({ verdict })}
      />
      {problem && (
        <p className="problem" role="alert">
          {problem}
        </p>
      )}

      <Guide guide={lead.guide} />

      {lead.quote && (
        <figure>
          <blockquote>{lead.quote}</blockquote>
          <figcaption>Word for word from the source</figcaption>
        </figure>
      )}
      <a className="button" href={lead.source_url} target="_blank" rel="noreferrer">
        Open the source
      </a>

      <dl className="facts">
        {facts.map(([name, value]) => (
          <div key={name}>
            <dt>{name}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>

      <h3>Why it scored {lead.score}</h3>
      <ul className="reasons">
        {lead.score_reasons.map((reason) => (
          <li key={reason.text}>
            <span>{reason.text}</span>
            <span>{reason.points > 0 ? `+${reason.points}` : reason.points}</span>
          </li>
        ))}
      </ul>

      <Note key={lead.id} note={lead.note} saving={saving} onSave={(note) => save({ note })} />

      {lead.same_company.length > 0 && (
        <>
          <h3>Other contracts of this company</h3>
          <ul className="others">
            {lead.same_company.map((other) => (
              <li key={other.id}>
                <Link to={linkTo(other.id)}>{other.title}</Link>
                <span className="muted">
                  {other.status === "open" ? other.signal : "Finished"}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
    </aside>
  );
}

function Guide({ guide }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    await navigator.clipboard.writeText(guide.message);
    setCopied(true);
  }

  return (
    <>
      <h3>In plain words</h3>
      <p>{guide.meaning}</p>
      {guide.offer && (
        <>
          <h3>What you could offer</h3>
          <p>{guide.offer}</p>
        </>
      )}
      {guide.steps.length > 0 && (
        <>
          <h3>What to do next</h3>
          <ol className="steps">
            {guide.steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </>
      )}
      {guide.message && (
        <>
          <h3>First message</h3>
          <p className="message">{guide.message}</p>
          <button type="button" onClick={copy}>
            {copied ? "Copied" : "Copy the message"}
          </button>
        </>
      )}
    </>
  );
}

function where({ place, country }) {
  if (place.toLowerCase().includes(country.toLowerCase())) return place || country;
  return [place, country].filter(Boolean).join(", ");
}

function Note({ note, saving, onSave }) {
  const [text, setText] = useState(note);
  const changed = text.trim() !== note;

  return (
    <form
      className="note"
      onSubmit={(event) => {
        event.preventDefault();
        onSave(text);
      }}
    >
      <label htmlFor="note">Your note</label>
      <textarea
        id="note"
        rows={3}
        maxLength={2000}
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      {changed && (
        <button type="submit" disabled={saving}>
          Save note
        </button>
      )}
    </form>
  );
}
