import { useState } from "react";

import { emailLink, readContact, searchLinks, whatsappLink } from "../utils/contact_action";
import { shortDate } from "../utils/format_action";
import Message from "./Message";
import Steps from "./Steps";

const PATH = ["Find a contact", "Send a message", "Get a reply", "Talk and show", "Agree"];
const MOST_FOLLOW_UPS = 2;

export default function Company_Steps({ lead, saving, save }) {
  const move = (stage) => () => save({ stage });
  const { stage, guide } = lead;

  if (stage === "skipped" || stage === "lost") {
    return (
      <section className="now">
        <h2>{stage === "skipped" ? "You skipped this company" : "This one said no"}</h2>
        <p>There is nothing to do here. Go back to Today for the next one.</p>
        <button type="button" onClick={move("new")} disabled={saving}>
          Start again with this company
        </button>
      </section>
    );
  }

  if (!guide.message) {
    return (
      <section className="now">
        <h2>Nothing to send</h2>
        <p>{guide.chance}</p>
        {lead.is_read && (
          <button type="button" onClick={move("skipped")} disabled={saving}>
            Skip this company
          </button>
        )}
      </section>
    );
  }

  if (stage === "new") return <First_Contact lead={lead} saving={saving} save={save} />;
  if (stage === "contacted") return <Waiting lead={lead} saving={saving} move={move} />;
  if (stage === "talking") return <Talking lead={lead} saving={saving} move={move} />;

  return (
    <section className="now">
      <Steps names={PATH} current={5} />
      <h2>They said yes. What to do now</h2>
      <ol className="numbered">
        <li>Write down what you will build, the price and the date, and have both sides sign it.</li>
        <li>Ask for the first payment before you start.</li>
        <li>Build the small first version, and show it to them every week.</li>
        <li>When it works, ask for the rest of the payment and agree on monthly help.</li>
        <li>Ask if they know another company that needs the same.</li>
      </ol>
    </section>
  );
}

function First_Contact({ lead, saving, save }) {
  const { guide } = lead;
  const [contact, setContact] = useState(lead.contact);
  const [finding, setFinding] = useState(!lead.contact);

  if (finding) {
    return (
      <section className="now">
        <Steps names={PATH} current={0} />
        <h2>Now: find a phone number or email</h2>
        <p>The official page does not give one. These searches are already filled in for you.</p>
        <div className="buttons">
          {searchLinks(lead).map(([name, url]) => (
            <a key={name} className="button" href={url} target="_blank" rel="noreferrer">
              {name}
            </a>
          ))}
        </div>
        <form
          onSubmit={async (event) => {
            event.preventDefault();
            await save({ contact });
            setFinding(false);
          }}
        >
          <label htmlFor="contact">Paste what you found</label>
          <div className="buttons">
            <input
              id="contact"
              value={contact}
              maxLength={200}
              placeholder="0803 123 4567 or name@company.com"
              onChange={(event) => setContact(event.target.value)}
            />
            <button type="submit" className="main" disabled={saving || !contact.trim()}>
              Next
            </button>
          </div>
        </form>
        <p>
          Found nothing?{" "}
          <button type="button" className="link" onClick={() => save({ stage: "skipped" })}>
            Skip this company
          </button>
        </p>
      </section>
    );
  }

  return (
    <section className="now">
      <Steps names={PATH} current={1} />
      <h2>Now: send this message</h2>
      <p>
        Ask for {guide.ask_for}. Put your name at the end first. If you call instead, say the same
        thing in your own words.
      </p>
      <Message text={guide.message} label="Copy the message">
        <Send_Link lead={lead} contact={lead.contact} message={guide.message} />
      </Message>
      <p>
        Contact: <strong>{lead.contact || contact}</strong>{" "}
        <button type="button" className="link" onClick={() => setFinding(true)}>
          Change
        </button>
      </p>
      <button
        type="button"
        className="main"
        onClick={() => save({ stage: "contacted" })}
        disabled={saving}
      >
        I sent it
      </button>
    </section>
  );
}

function Send_Link({ lead, contact, message }) {
  const { email, phone } = readContact(contact, lead.country);
  if (email) {
    return (
      <a className="button" href={emailLink(email, lead.guide.subject, message)}>
        Open in email
      </a>
    );
  }
  if (phone) {
    return (
      <a className="button" href={whatsappLink(phone, message)} target="_blank" rel="noreferrer">
        Open in WhatsApp
      </a>
    );
  }
  return null;
}

function Waiting({ lead, saving, move }) {
  const due = new Date(lead.follow_up_at) <= new Date();
  const enough = lead.follow_ups >= MOST_FOLLOW_UPS;

  return (
    <section className="now">
      <Steps names={PATH} current={2} />
      {!due && (
        <>
          <h2>Now: wait for a reply</h2>
          <p>Iwenna will remind you on {shortDate(lead.follow_up_at)} if you hear nothing.</p>
        </>
      )}
      {due && !enough && (
        <>
          <h2>Now: send a follow-up</h2>
          <p>Many people answer the second message, not the first.</p>
          <Message text={lead.guide.follow_up} label="Copy the message">
            <Send_Link lead={lead} contact={lead.contact} message={lead.guide.follow_up} />
          </Message>
        </>
      )}
      {due && enough && (
        <>
          <h2>Now: let this one go</h2>
          <p>You wrote three times with no answer. Spend your time on the next company.</p>
        </>
      )}
      <div className="buttons">
        <button type="button" className="main" onClick={move("talking")} disabled={saving}>
          They replied
        </button>
        {due && !enough && (
          <button type="button" onClick={move("contacted")} disabled={saving}>
            I sent the follow-up
          </button>
        )}
        <button type="button" onClick={move("lost")} disabled={saving}>
          {due && enough ? "Let it go" : "They said no"}
        </button>
      </div>
    </section>
  );
}

function Talking({ lead, saving, move }) {
  const { guide } = lead;
  return (
    <section className="now">
      <Steps names={PATH} current={3} />
      <h2>Now: talk, show, then give a price</h2>
      <h3>1. Ask these questions first</h3>
      <ul className="bulleted">
        {guide.questions.map((question) => (
          <li key={question}>{question}</li>
        ))}
        <li>What would it be worth to you to have this solved?</li>
      </ul>
      <h3>2. Show them a small demo</h3>
      <p>Copy this into Claude to get a demo you can open on your phone and show them.</p>
      <Message text={guide.demo_brief} label="Copy for Claude" />
      <h3>3. Send a short offer</h3>
      <p>
        Fill in the parts in [brackets]. For the price, count the days it will take you, multiply by
        what a day of your work costs, and add some for changes.
      </p>
      <Message text={guide.proposal} label="Copy the offer" />
      <div className="buttons">
        <button type="button" className="main" onClick={move("won")} disabled={saving}>
          They said yes
        </button>
        <button type="button" onClick={move("lost")} disabled={saving}>
          They said no
        </button>
      </div>
    </section>
  );
}
