import json
import re
from datetime import timedelta

from app.sources.Source_base import Source_base, Source_Error
from app.utils.text_action import (
    clean_html,
    company_key,
    hide_contacts,
    looks_like_person,
    shorten,
    tidy_name,
    tidy_sentence,
)
from app.utils.time_action import add_duration, end_of_day, long_date, parse_date, utcnow

API = "https://search.worldbank.org/api/v2/procnotices"
NOTICE = "https://projects.worldbank.org/en/projects-operations/procurement-detail/"
PAGE = 100
FIRST_RUN_PAGES = 20
OVERLAP = timedelta(days=21)

SOFTWARE_SEARCHES = (
    "software", "information system", "website", "web portal", "mobile application",
    "digital platform", "management information system", "database",
)  # fmt: skip
TENDER_TYPES = (
    "Invitation for Bids",
    "Request for Expression of Interest",
    "Invitation for Prequalification",
)
AFRICA = {
    "Africa", "Angola", "Benin", "Botswana", "Burkina Faso", "Burundi", "Cabo Verde", "Cameroon",
    "Central African Republic", "Chad", "Comoros", "Congo, Democratic Republic of",
    "Congo, Republic of", "Cote d'Ivoire", "Côte d'Ivoire", "Djibouti", "Equatorial Guinea",
    "Eritrea", "Eswatini", "Ethiopia", "Gabon", "Gambia, The", "Ghana", "Guinea",
    "Guinea-Bissau", "Kenya", "Lesotho", "Liberia", "Madagascar", "Malawi", "Mali", "Mauritania",
    "Mauritius", "Mozambique", "Namibia", "Niger", "Nigeria", "Rwanda", "Sao Tome and Principe",
    "Senegal", "Seychelles", "Sierra Leone", "Somalia", "Somalia, Federal Republic of",
    "South Africa", "South Sudan", "Sudan", "Tanzania", "Togo", "Uganda", "Zambia", "Zimbabwe",
    "Eastern and Southern Africa", "Western and Central Africa", "Eastern Africa",
    "Western Africa", "Southern Africa", "Central Africa",
}  # fmt: skip

# The names and nationalities of a winner's owners. Iwenna never keeps these.
OWNERS = re.compile(
    r"Beneficial Ownership Details.*?"
    r"(?=Scores Technical|Signed Contract|(?:Evaluated|Rejected|Awarded) \w+\(s\):|$)"
)
WINNERS = re.compile(
    r"Awarded (?:Bidder|Firm|Consultant)\(s\):(.*?)(?=(?:Evaluated|Rejected) \w+\(s\):|$)"
)
WINNER = re.compile(r"^(?P<name>.{2,200}?) \((?P<id>\d{3,})\) ?(?P<address>.*)$")
AFTER_COUNTRY = re.compile(r" ?\b(?:Registry ID|Bid Price|Evaluat|Signed|Scores|Final|Price:).*$")
PRICE = re.compile(
    r"Signed Contract [Pp]rice (?:([A-Z]{3}) ([\d,]+(?:\.\d+)?))?"
    r"(?: Price: Currency: Amount:(?: [^)]*\) [\d.,]+)?)?"
)
COUNTRY = re.compile(
    r"Nigeria|China|India|France|Germany|United Kingdom|United States(?: of America)?|"
    r"United Arab Emirates|South Africa|Ghana|Kenya|Lebanon|Egypt, Arab Republic of|Turkiye|"
    r"Spain|Italy|Netherlands|Switzerland|New Zealand|Israel|Portugal"
)


def read_winners(section):
    """
    The winners in a notice, each as (name, id, address, country, currency, amount).

    The page repeats "NAME (id) address Country: X price" with nothing between the winners, and
    partners in a joint venture come one after another with one price at the end.
    """
    first, *rest = section.split("Country: ")
    before, winners = first.strip(), []
    for after in rest:
        winner = WINNER.match(before)
        price = PRICE.search(after)
        known = COUNTRY.match(after)
        country = known[0] if known else AFTER_COUNTRY.sub("", after).strip()
        # What is left behind this winner starts with the name of the next one.
        before = after[price.end() if price else len(country) :].strip()
        if winner:
            money = (price[1], float(price[2].replace(",", ""))) if price and price[2] else None
            winners.append([winner["name"], winner["id"], winner["address"], country, money])
    shared = None
    for winner in reversed(winners):
        shared = winner[4] = winner[4] or shared
    return winners


class World_Bank(Source_base):
    """Contract awards in Nigeria become companies. Open notices become tenders."""

    name = "world_bank"
    label = "World Bank"

    def collect(self):
        # NOTE: STEP 1 - Everything new in Nigeria, awards and tenders together
        for notice in self.nigerian_notices():
            if notice.get("notice_type") == "Contract Award":
                yield from self.award_leads(notice)
            else:
                yield from self.tender_leads(notice)

        # NOTE: STEP 2 - Software tenders in the rest of Africa
        for search in SOFTWARE_SEARCHES:
            for notice_type in TENDER_TYPES:
                for notice in self.page(0, qterm=search, notice_type_exact=notice_type):
                    if notice.get("project_ctry_name") in AFRICA - {"Nigeria"}:
                        yield from self.tender_leads(notice)

    def nigerian_notices(self):
        since = self.last_success - OVERLAP if self.last_success else None
        for number in range(FIRST_RUN_PAGES):
            notices = self.page(number * PAGE, project_ctry_name="Nigeria")
            if number == 0 and not notices:
                raise Source_Error("World Bank returned no Nigerian notices, which is not normal.")
            yield from notices
            oldest = parse_date(notices[-1].get("noticedate"), "%d-%b-%Y") if notices else None
            if len(notices) < PAGE or (since and oldest and oldest < since):
                return

    def page(self, offset, **filters):
        params = {
            "format": "json", "srt": "noticedate", "order": "desc", "rows": PAGE, "os": offset,
        }  # fmt: skip
        body = self.get(API, {**params, **filters})
        try:
            found = json.loads(body).get("procnotices", [])
        except (ValueError, AttributeError) as error:
            raise Source_Error("World Bank sent an answer that could not be read.") from error
        return list(found.values()) if isinstance(found, dict) else found

    def award_leads(self, notice):
        text = OWNERS.sub("", clean_html(notice.get("notice_text")))
        winners = WINNERS.search(text)
        awarded = re.search(r"Award Issued \(YYYY/MM/DD\) (\d{4}/\d\d/\d\d)", text)
        length = re.search(r"Duration of Contract ([\d.]+) (Day|Week|Month|Year)", text)
        if not winners or not awarded:
            return
        award_date = parse_date(awarded[1], "%Y/%m/%d")
        published = parse_date(notice.get("noticedate"), "%d-%b-%Y")
        if not award_date or (published and award_date > published + timedelta(days=2)):
            award_date = published
        ends_at = add_duration(award_date, length[1], length[2]) if length else None
        if not ends_at or ends_at < utcnow():
            return

        scope = re.search(r"Scope of Contract: (.*?) Notice Version", text)
        description = tidy_sentence(notice.get("bid_description"))
        title = tidy_sentence(scope[1]) if scope else description
        project = notice.get("project_name", "")
        reference = notice.get("bid_reference_no", "")
        for raw_name, winner_id, address, country, money in read_winners(winners[1]):
            name = tidy_name(raw_name)
            if notice.get("procurement_group") == "CS" and looks_like_person(name):
                continue
            currency, amount = money if money and money[1] else ("", None)
            worth = f" worth {currency} {amount:,.0f}" if amount else ""
            yield self.make_lead(
                key=f"world_bank:award:{reference or notice['id']}:{winner_id}",
                kind="company",
                company=name,
                company_key=company_key(name),
                country=country,
                place=shorten(tidy_sentence(address), 160),
                title=shorten(title, 400),
                project=project,
                signal=(
                    f"Won a World Bank contract{worth} on {long_date(award_date)}, "
                    f"running until about {long_date(ends_at)}."
                ),
                text=shorten(" | ".join(dict.fromkeys((title, description))), 1500),
                reference=reference,
                group=notice.get("procurement_group", ""),
                notice_type="Contract Award",
                signal_date=award_date,
                ends_at=end_of_day(ends_at),
                amount=amount,
                currency=currency,
                source_url=NOTICE + notice["id"],
            )

    def tender_leads(self, notice):
        published = parse_date(notice.get("noticedate"), "%d-%b-%Y")
        deadline = parse_date(str(notice.get("submission_deadline_date") or "")[:10])
        # A general notice has no deadline. It announces work, so it stays for 90 days.
        closes = deadline or (published + timedelta(days=90) if published else None)
        if not closes or end_of_day(closes) < utcnow():
            return
        title = tidy_sentence(notice.get("bid_description") or notice.get("project_name"))
        reference = notice.get("bid_reference_no") or notice["id"]
        notice_type = notice.get("notice_type", "")
        yield self.make_lead(
            key=f"world_bank:tender:{reference}",
            kind="tender",
            company=notice.get("contact_organization", ""),
            company_key=company_key(notice.get("contact_organization", "")),
            country=notice.get("project_ctry_name", ""),
            title=shorten(title, 400),
            project=notice.get("project_name", ""),
            signal=(
                f"{notice_type}, closing on {long_date(deadline)}."
                if deadline
                else f"{notice_type}, with no closing date given."
            ),
            text=hide_contacts(clean_html(notice.get("notice_text")))[:6000],
            reference=reference,
            group=notice.get("procurement_group", ""),
            notice_type=notice_type,
            signal_date=published,
            ends_at=end_of_day(closes),
            source_url=NOTICE + notice["id"],
        )
