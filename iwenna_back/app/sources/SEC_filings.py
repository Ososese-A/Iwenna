import json
import re
from datetime import timedelta

from app.sources.Source_base import Source_base, Source_Error
from app.utils.text_action import clean_html, company_key, shorten, tidy_name
from app.utils.time_action import long_date, parse_date, utcnow

SEARCH = "https://efts.sec.gov/LATEST/search-index"
FILE = "https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{file}"
FIRST_RUN_DAYS = 90
MAX_NEW = 8
LEAD_LIFE = timedelta(days=180)

# What a company writes when its own systems hold it back.
PHRASES = (
    "replace our legacy systems",
    "our legacy systems",
    "reliance on manual processes",
    "manual processes and spreadsheets",
    "outdated information systems",
)
# Businesses that sell software or IT services themselves.
SELLS_SOFTWARE = {"7370", "7371", "7372", "7373", "7374", "3570", "3571", "3572", "3576", "3577"}


class SEC_filings(Source_base):
    """US companies that say in their yearly report (10-K) that their systems are a problem."""

    name = "sec"
    label = "SEC filings"

    def __init__(self, contact_email="", **options):
        super().__init__(contact_email, **options)
        # The SEC asks every program to say who runs it.
        self.session.headers["User-Agent"] = f"Umaemi {contact_email}"

    def collect(self):
        added = 0
        for phrase, hit in self.hits():
            if added == MAX_NEW:
                return
            facts = hit["_source"]
            cik = facts["ciks"][0].lstrip("0")
            key = f"sec:{cik}:{facts['adsh']}"
            if SELLS_SOFTWARE & set(facts.get("sics") or []) or self.known(key):
                continue
            lead = self.filing_lead(key, cik, phrase, hit)
            if lead:
                added += 1
                yield lead

    def hits(self):
        today = utcnow()
        since = self.last_success or today - timedelta(days=FIRST_RUN_DAYS)
        # Filings can appear in the search a few days late.
        since -= timedelta(days=5)
        seen = set()
        for phrase in PHRASES:
            body = self.get(
                SEARCH,
                {
                    "q": f'"{phrase}"',
                    "forms": "10-K",
                    "startdt": since.strftime("%Y-%m-%d"),
                    "enddt": today.strftime("%Y-%m-%d"),
                },
            )
            try:
                found = json.loads(body)["hits"]["hits"]
            except (ValueError, KeyError, TypeError) as error:
                raise Source_Error("SEC filings sent an answer that could not be read.") from error
            for hit in found:
                adsh = hit["_source"]["adsh"]
                if adsh not in seen:
                    seen.add(adsh)
                    yield phrase, hit

    def filing_lead(self, key, cik, phrase, hit):
        facts = hit["_source"]
        file_name = hit["_id"].split(":", 1)[1]
        url = FILE.format(cik=cik, folder=facts["adsh"].replace("-", ""), file=file_name)
        page = clean_html(self.get(url).decode("utf-8", "replace"))
        passage = self.passage(page, phrase)
        filed = parse_date(facts["file_date"])
        if not passage or not filed:
            return None
        name = tidy_name(re.sub(r"\s*\((?:[A-Z0-9., -]+|CIK \d+)\)", "", facts["display_names"][0]))
        return self.make_lead(
            key=key,
            kind="company",
            company=name,
            company_key=company_key(name),
            country="United States" if self.is_american(facts) else "",
            place=(facts.get("biz_locations") or [""])[0],
            title=f"Yearly report mentions “{phrase}”",
            signal=f"Wrote about “{phrase}” in the yearly report filed on {long_date(filed)}.",
            text=passage,
            reference=facts["adsh"],
            notice_type="10-K",
            signal_date=filed,
            ends_at=filed + LEAD_LIFE,
            source_url=url,
        )

    @staticmethod
    def passage(page, phrase):
        """The words around the phrase, cut at sentence ends."""
        found = re.search(re.escape(phrase).replace(r"\ ", r"\s+"), page, re.IGNORECASE)
        if not found:
            return ""
        before = page[max(0, found.start() - 500) : found.start()]
        after = page[found.start() : found.end() + 600]
        before = before.split(". ", 1)[1] if before.count(". ") > 1 else before
        after = after.rsplit(". ", 1)[0] + "." if ". " in after else after
        return shorten(before + after, 1200)

    @staticmethod
    def is_american(facts):
        place = (facts.get("biz_locations") or [""])[0]
        return bool(re.search(r", [A-Z]{2}$", place))
