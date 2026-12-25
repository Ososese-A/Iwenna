import { useState } from "react";

import { daysLeft, shortDate } from "../utils/format_action";
import Message from "./Message";
import Steps from "./Steps";

const PATH = ["Check the rules", "Prepare", "Send", "Hear the result"];
const ANSWERS = [
  ["alone", "Yes, we meet all of them"],
  ["partner", "No, or I am not sure"],
];

export default function Tender_Steps({ lead, saving, save }) {
  const [answer, setAnswer] = useState("");
  const move = (stage) => () => save({ stage });
  const source = (
    <a className="button" href={lead.source_url} target="_blank" rel="noreferrer">
      Open the official page
    </a>
  );

  if (["skipped", "lost", "won"].includes(lead.stage)) {
    return (
      <section className="now">
        <h2>
          {
            {
              skipped: "You skipped this job",
              lost: "Umaemi did not get this one",
              won: "Umaemi won this job",
            }[lead.stage]
          }
        </h2>
        <p>
          {lead.stage === "won"
            ? "Read the contract with a lawyer before you sign it, and check the payment dates."
            : "There is nothing to do here. Go back to Today for the next one."}
        </p>
        {lead.stage !== "won" && (
          <button type="button" onClick={move("new")} disabled={saving}>
            Start again with this job
          </button>
        )}
      </section>
    );
  }

  if (lead.stage === "sent") {
    return (
      <section className="now">
        <Steps names={PATH} current={3} />
        <h2>Now: wait for the result</h2>
        <p>Government offices can take months to answer.</p>
        <div className="buttons">
          <button type="button" className="main" onClick={move("won")} disabled={saving}>
            We won
          </button>
          <button type="button" onClick={move("lost")} disabled={saving}>
            We did not win
          </button>
        </div>
      </section>
    );
  }

  if (lead.stage === "preparing") {
    return (
      <section className="now">
        <Steps names={PATH} current={1} />
        <h2>
          Now: prepare it before {shortDate(lead.ends_at)} ({daysLeft(lead.ends_at)})
        </h2>
        <ol className="numbered">
          <li>{lead.guide.answer}</li>
          <li>
            Collect the usual papers: company registration, tax clearance, bank statements and
            descriptions of past work.
          </li>
          <li>Send it at least one day early. Late ones are not opened.</li>
        </ol>
        <div className="buttons">
          <button type="button" className="main" onClick={move("sent")} disabled={saving}>
            I sent it
          </button>
          {source}
          <button type="button" onClick={move("skipped")} disabled={saving}>
            Stop
          </button>
        </div>
      </section>
    );
  }

  return (
    <section className="now">
      <Steps names={PATH} current={0} />
      <h2>Now: check if Umaemi may apply</h2>
      <p>
        Open the official page and look for “qualification” or “experience”. It says how many years,
        how much yearly income and which past jobs a company needs.
      </p>
      <div className="buttons">{source}</div>
      <fieldset>
        <legend>Does Umaemi meet the rules?</legend>
        {ANSWERS.map(([value, label]) => (
          <label key={value} className="check">
            <input
              type="radio"
              name="rules"
              checked={answer === value}
              onChange={() => setAnswer(value)}
            />
            {label}
          </label>
        ))}
      </fieldset>
      {answer === "partner" && (
        <>
          <p>
            Then do not apply alone. Find a larger company that does this kind of work, and offer to
            build the software part. You can send them this:
          </p>
          <Message text={lead.guide.message} label="Copy the message" />
        </>
      )}
      <div className="buttons">
        {answer && (
          <button type="button" className="main" onClick={move("preparing")} disabled={saving}>
            {answer === "alone" ? "Start preparing" : "I found a partner"}
          </button>
        )}
        <button type="button" onClick={move("skipped")} disabled={saving}>
          Skip this job
        </button>
      </div>
    </section>
  );
}
