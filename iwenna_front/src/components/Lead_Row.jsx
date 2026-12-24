import { Link } from "react-router-dom";

import { daysLeft } from "../utils/format_action";

const VERDICT_LABELS = { worth_it: "Worth it", maybe: "Maybe", not_worth_it: "Not worth it" };

export default function Lead_Row({ lead, to, open }) {
  const isCompany = lead.kind === "company";
  const place = [lead.country, isCompany ? lead.source_label : lead.company].filter(Boolean);
  const more = lead.company_contracts - 1;

  return (
    <li>
      <Link to={to} className="lead_row" aria-current={open ? "true" : undefined}>
        <span className="score">{lead.score}</span>
        <span className="lead_main">
          <strong>{isCompany ? lead.company : lead.title}</strong>
          {isCompany && <span className="lead_title">{lead.title}</span>}
          <span className="lead_facts">
            {place.join(", ")}
            {more > 0 && `, and ${more} more running ${more === 1 ? "contract" : "contracts"}`}
          </span>
        </span>
        <span className="lead_side">
          {lead.has_offer && isCompany && <span className="offer">{lead.offer}</span>}
          {!lead.is_read && <span className="unread">Not read yet</span>}
          <span>{daysLeft(lead.ends_at)}</span>
          {VERDICT_LABELS[lead.verdict] && (
            <span className={`mark ${lead.verdict}`}>{VERDICT_LABELS[lead.verdict]}</span>
          )}
        </span>
      </Link>
    </li>
  );
}
