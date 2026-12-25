import { Link } from "react-router-dom";

import { useLoad } from "../utils/use_load";

const FLOW = [
  ["The World Bank", "lends money to the government"],
  ["The government", "pays a company to do the work"],
  ["The company", "has money, a deadline and a lot to manage"],
  ["Umaemi", "sells that company software that makes it easier"],
];

const STEPS = [
  ["Find a contact", "Iwenna opens a search for you. You look for a phone number or email."],
  ["Send a message", "The message is written. You add your name and send it."],
  ["Get a reply", "Most will not answer the first time. Iwenna tells you when to follow up."],
  ["Talk and show", "You ask the questions on the screen, then show a small demo."],
  ["Agree", "You send a short offer with a price. If they say yes, you take a first payment."],
];

const WORDS = [
  ["Contract award", "The work is taken. The page tells you who won it."],
  ["Tender, or invitation for bids", "The work is open. Companies send an offer with a price."],
  ["Expression of interest", "An early step. Companies only say that they want the work."],
  ["Lot", "One slice of a big job. Different companies can win different lots."],
  ["Yearly report (10-K)", "What US companies must publish every year, problems included."],
];

export default function How_It_Works() {
  const { answer, error } = useLoad("/offers");

  return (
    <section className="page">
      <div>
        <h1>How it works</h1>
        <p className="lead_in">
          Iwenna finds companies that have just been given money to do a job. Umaemi sells them
          software or a website that helps them do it.
        </p>
      </div>

      <h2>Where the money comes from</h2>
      <ol className="flow">
        {FLOW.map(([who, what]) => (
          <li key={who}>
            <strong>{who}</strong>
            <span>{what}</span>
          </li>
        ))}
      </ol>
      <p>
        For example, a builder wins a contract for ten schools in different towns. The office has to
        know how every site is doing and report it to the government. Umaemi can build the app for
        that.
      </p>

      <h2>What you do</h2>
      <ol className="numbered">
        {STEPS.map(([name, text]) => (
          <li key={name}>
            <strong>{name}.</strong> {text}
          </li>
        ))}
      </ol>
      <p>
        Only a few of the companies you write to will answer, and that is normal. Contacting one to
        three every weekday matters more than picking the perfect one.
      </p>

      <h2>Companies or open jobs?</h2>
      <p>
        <Link to="/companies">Companies</Link> already have the work, and you sell to them. Start
        here. <Link to="/tenders">Open jobs</Link> are work that Umaemi could win itself, but they
        ask for more papers and more past work.
      </p>

      <h2>What Umaemi can sell</h2>
      {error && <p className="problem">{error}</p>}
      <div className="offers">
        {(answer?.data || []).map((offer) => (
          <details key={offer.key}>
            <summary>{offer.name}</summary>
            <p>{offer.what}</p>
            <p className="muted">The first version has:</p>
            <ul className="bulleted">
              {offer.parts.map((part) => (
                <li key={part}>{part}</li>
              ))}
            </ul>
          </details>
        ))}
      </div>

      <h2>Words on the official pages</h2>
      <dl className="words">
        {WORDS.map(([word, meaning]) => (
          <div key={word}>
            <dt>{word}</dt>
            <dd>{meaning}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
