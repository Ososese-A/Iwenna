import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import Company_Steps from "../components/Company_Steps";
import Tender_Steps from "../components/Tender_Steps";
import { api } from "../utils/api_action";
import { money, shortDate } from "../utils/format_action";
import { useLoad } from "../utils/use_load";

export default function Lead({ kind }) {
  const { leadId } = useParams();
  const { answer, error, load, setAnswer } = useLoad(`/leads/${leadId}`);
  const [saving, setSaving] = useState(false);
  const [problem, setProblem] = useState("");
  const lead = answer?.data;
  const isCompany = kind === "company";
  const back = isCompany ? ["/companies", "All companies"] : ["/tenders", "All jobs"];

  async function save(body) {
    setSaving(true);
    setProblem("");
    try {
      setAnswer(await api(`/leads/${leadId}`, { method: "PATCH", body }));
      if (body.stage) window.scrollTo?.(0, 0);
    } catch (failure) {
      setProblem(failure.message);
    }
    setSaving(false);
  }

  if (!lead) {
    return (
      <section className="page">
        <Link to={back[0]}>{back[1]}</Link>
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
      </section>
    );
  }

  const Steps = isCompany ? Company_Steps : Tender_Steps;

  return (
    <article className="page lead_page">
      <Link to={back[0]}>{back[1]}</Link>
      <header>
        <h1>{isCompany ? lead.company : lead.headline}</h1>
        {isCompany && <p className="lead_in">{lead.headline}</p>}
      </header>

      <section className="plain">
        <h2>What this is</h2>
        <p>{lead.guide.happened}</p>
        <h2>{isCompany ? "Why Umaemi should care" : "Can Umaemi do it?"}</h2>
        <p>{lead.guide.chance}</p>
        {lead.guide.offer && (
          <>
            <h2>What to sell them</h2>
            <p>
              <strong>{lead.guide.offer.name}.</strong> {lead.guide.offer.what}
            </p>
          </>
        )}
      </section>

      {problem && (
        <p className="problem" role="alert">
          {problem}
        </p>
      )}
      <Steps key={`${lead.id}${lead.stage}${lead.follow_ups}`} lead={lead} saving={saving} save={save} />

      <Note key={lead.id} note={lead.note} saving={saving} onSave={(note) => save({ note })} />
      <Details lead={lead} isCompany={isCompany} />
    </article>
  );
}

function Note({ note, saving, onSave }) {
  const [text, setText] = useState(note);

  return (
    <form
      className="note"
      onSubmit={(event) => {
        event.preventDefault();
        onSave(text);
      }}
    >
      <label htmlFor="note">Your notes</label>
      <textarea
        id="note"
        rows={3}
        maxLength={2000}
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      {text.trim() !== note && (
        <button type="submit" disabled={saving}>
          Save notes
        </button>
      )}
    </form>
  );
}

function Details({ lead, isCompany }) {
  const facts = [
    ["Full title", lead.title],
    ["Address", isCompany && lead.place],
    ["Exact amount", isCompany && lead.amount && money(lead.amount, lead.currency)],
    ["Project", lead.project],
    ["Date", shortDate(lead.signal_date)],
    ["Type of notice", lead.notice_type],
    ["Reference", lead.reference],
    ["The AI read", lead.quote && `“${lead.quote}”`],
  ].filter(([, value]) => value);

  return (
    <details className="details">
      <summary>Official details</summary>
      <p>
        You do not need these to contact anyone. They show where the information comes from.{" "}
        <a href={lead.source_url} target="_blank" rel="noreferrer">
          Open the official page
        </a>
      </p>
      <dl className="facts">
        {facts.map(([name, value]) => (
          <div key={name}>
            <dt>{name}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      <h3>
        {lead.match}, {lead.score} of 100
      </h3>
      <ul className="reasons">
        {lead.score_reasons.map((reason) => (
          <li key={reason.text}>
            <span>{reason.text}</span>
            <span>{reason.points > 0 ? `+${reason.points}` : reason.points}</span>
          </li>
        ))}
      </ul>
      {lead.same_company.length > 0 && (
        <>
          <h3>Other contracts of this company</h3>
          <ul className="others">
            {lead.same_company.map((other) => (
              <li key={other.id}>
                <Link to={`/companies/${other.id}`}>{other.headline}</Link>{" "}
                <span className="muted">
                  {[other.money, other.status === "closed" && "finished"].filter(Boolean).join(", ")}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
    </details>
  );
}
