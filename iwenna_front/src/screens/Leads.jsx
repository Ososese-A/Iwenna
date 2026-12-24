import { useCallback, useEffect, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";

import Lead_Panel from "../components/Lead_Panel";
import Lead_Row from "../components/Lead_Row";
import { download } from "../utils/api_action";
import { useLoad } from "../utils/use_load";

const SHOW = {
  company: [
    ["best", "Best matches"],
    ["to_mark", "To mark"],
    ["worth_it", "Worth it"],
    ["maybe", "Maybe"],
    ["not_worth_it", "Not worth it"],
    ["all", "Everything"],
  ],
  tender: [
    ["best", "Software work"],
    ["to_mark", "To mark"],
    ["worth_it", "Worth it"],
    ["maybe", "Maybe"],
    ["not_worth_it", "Not worth it"],
    ["all", "Everything"],
  ],
};
const WORDS = {
  company: { title: "Companies", one: "company", many: "companies", base: "/companies" },
  tender: { title: "Tenders", one: "tender", many: "tenders", base: "/tenders" },
};

export default function Leads({ kind }) {
  const { leadId } = useParams();
  const [params, setParams] = useSearchParams();
  const [typed, setTyped] = useState(params.get("search") || "");
  const [problem, setProblem] = useState("");
  const words = WORDS[kind];
  const show = params.get("show") || "best";
  const search = params.get("search") || "";
  const page = params.get("page") || "1";

  const query = new URLSearchParams({ kind, show, search, page });
  const { answer, error, load } = useLoad(`/leads?${query}`);
  const { total = 0, pages = 1 } = answer?.meta || {};

  const change = useCallback(
    (changes) => {
      setParams(
        (old) => {
          const next = new URLSearchParams(old);
          for (const [name, value] of Object.entries({ page: "", ...changes })) {
            if (value) next.set(name, value);
            else next.delete(name);
          }
          return next;
        },
        { replace: true },
      );
    },
    [setParams],
  );

  // Search a moment after the typing stops.
  useEffect(() => {
    if (typed === search) return undefined;
    const timer = setTimeout(() => change({ search: typed }), 300);
    return () => clearTimeout(timer);
  }, [typed, search, change]);

  const linkTo = (id) => ({ pathname: `${words.base}/${id}`, search: params.toString() });

  async function exportList() {
    setProblem("");
    try {
      await download(`/leads/export?${query}`, `iwenna-${words.many}.csv`);
    } catch (failure) {
      setProblem(failure.message);
    }
  }

  return (
    <div className={leadId ? "leads with_panel" : "leads"}>
      <section aria-labelledby="leads_title">
        <div className="page_head">
          <h1 id="leads_title">{words.title}</h1>
          <button type="button" onClick={exportList} disabled={!total}>
            Export this list
          </button>
        </div>
        <div className="filters">
          <label>
            <span>Show</span>
            <select value={show} onChange={(event) => change({ show: event.target.value })}>
              {SHOW[kind].map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <label className="search">
            <span>Search</span>
            <input
              type="search"
              value={typed}
              maxLength={100}
              onChange={(event) => setTyped(event.target.value)}
            />
          </label>
        </div>
        {(error || problem) && (
          <p className="problem" role="alert">
            {error || problem}{" "}
            <button type="button" className="link" onClick={load}>
              Try again
            </button>
          </p>
        )}
        {!answer && !error && <p className="muted">Loading…</p>}
        {answer && (
          <>
            <p className="muted" role="status">
              {total} {total === 1 ? words.one : words.many}
            </p>
            <ul className="lead_list">
              {answer.data.map((lead) => (
                <Lead_Row key={lead.id} lead={lead} to={linkTo(lead.id)} open={lead.id === leadId} />
              ))}
            </ul>
            {total === 0 && <Empty filtered={show !== "best" || search} words={words} />}
            {pages > 1 && (
              <nav className="pages" aria-label="Pages">
                <button
                  type="button"
                  disabled={page === "1"}
                  onClick={() => change({ page: String(Number(page) - 1) })}
                >
                  Previous
                </button>
                <span>
                  Page {page} of {pages}
                </span>
                <button
                  type="button"
                  disabled={Number(page) >= pages}
                  onClick={() => change({ page: String(Number(page) + 1) })}
                >
                  Next
                </button>
              </nav>
            )}
          </>
        )}
      </section>
      {leadId && (
        <Lead_Panel
          key={leadId}
          leadId={leadId}
          closeTo={{ pathname: words.base, search: params.toString() }}
          linkTo={linkTo}
          onChange={load}
        />
      )}
    </div>
  );
}

function Empty({ filtered, words }) {
  return (
    <p className="empty">
      {filtered
        ? `No ${words.many} match. Change the filter or the search.`
        : `No ${words.many} yet. Open Runs and press Run now to collect them.`}
    </p>
  );
}
