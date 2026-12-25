import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import Lead_Card from "../components/Lead_Card";
import { download } from "../utils/api_action";
import { STAGES } from "../utils/stages";
import { useLoad } from "../utils/use_load";

const WORDS = {
  company: {
    title: "Companies",
    text: "Companies that just won paid work, or that say their systems are a problem. You sell to them.",
    file: "iwenna-companies.csv",
  },
  tender: {
    title: "Open jobs",
    text: "Work that a public office wants done. Nobody has won it yet, so Umaemi can apply.",
    file: "iwenna-jobs.csv",
  },
};

export default function Leads({ kind }) {
  const [params, setParams] = useSearchParams();
  const [typed, setTyped] = useState(params.get("search") || "");
  const [problem, setProblem] = useState("");
  const words = WORDS[kind];
  const show = params.get("show") || "new";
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

  async function exportList() {
    setProblem("");
    try {
      await download(`/leads/export?${query}`, words.file);
    } catch (failure) {
      setProblem(failure.message);
    }
  }

  return (
    <section className="page" aria-labelledby="leads_title">
      <div>
        <h1 id="leads_title">{words.title}</h1>
        <p className="lead_in">{words.text}</p>
      </div>
      <div className="tabs" role="group" aria-label="Show">
        {STAGES[kind].map(([value, label]) => (
          <button
            key={value}
            type="button"
            aria-pressed={show === value}
            onClick={() => change({ show: value })}
          >
            {label}
          </button>
        ))}
      </div>
      <label className="search">
        <span>Search</span>
        <input
          type="search"
          value={typed}
          maxLength={100}
          placeholder="A name, a place or a kind of work"
          onChange={(event) => setTyped(event.target.value)}
        />
      </label>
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
          <ul className="lead_list">
            {answer.data.map((lead) => (
              <Lead_Card key={lead.id} lead={lead} />
            ))}
          </ul>
          {total === 0 && (
            <p className="empty">
              {search ? "Nothing matches this search." : "Nothing here yet."}
            </p>
          )}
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
          {total > 0 && (
            <button type="button" className="quiet export" onClick={exportList}>
              Save this list as a spreadsheet ({total})
            </button>
          )}
        </>
      )}
    </section>
  );
}
