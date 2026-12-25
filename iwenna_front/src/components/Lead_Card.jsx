import { Link } from "react-router-dom";

import { daysLeft, shortDate } from "../utils/format_action";

export default function Lead_Card({ lead, action = "Open" }) {
  const isCompany = lead.kind === "company";
  const facts = isCompany
    ? [lead.money && `${lead.money} contract`]
    : [`Closes ${shortDate(lead.ends_at)}`, daysLeft(lead.ends_at)];

  return (
    <li>
      <Link className="lead_card" to={`${isCompany ? "/companies" : "/tenders"}/${lead.id}`}>
        <span className="lead_words">
          <strong>{isCompany ? lead.company : lead.headline}</strong>
          <span>
            {isCompany
              ? lead.headline
              : [lead.company, lead.country].filter(Boolean).join(", ")}
          </span>
          <span className="muted">{facts.filter(Boolean).join(", ")}</span>
        </span>
        <span className="sell">
          {isCompany && lead.offer && (
            <>
              <span className="muted">Sell them</span>
              {lead.offer}
            </>
          )}
          {!lead.is_read && <span className="muted">The AI has not read this yet</span>}
        </span>
        <span className="go">{action}</span>
      </Link>
    </li>
  );
}
