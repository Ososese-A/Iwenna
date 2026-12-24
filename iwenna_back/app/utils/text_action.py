import html
import re

COMPANY_SUFFIXES = {
    "ltd", "limited", "plc", "llc", "inc", "nig", "nigeria", "company", "co", "corp",
    "corporation", "lp", "the", "and",
}  # fmt: skip

BUSINESS_WORDS = (
    "ltd", "limited", "plc", "consult", "konsult", "advis", "associat", "found", "fund", "initiat",
    "centre", "center", "network", "company", "service", "nigeria", "group", "partner", "tech",
    "engineer", "enterprise", "solution", "global", "international", "institute", "universit",
    "council", "society", "organi", "agency", "hub", "lab", "system", "media", "health", "inc",
    "venture", "resource", "project", "develop", "analy", "research", "studio", "digital", "concept",
)  # fmt: skip


def clean_html(value):
    value = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", value or "")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", value))).strip()


def company_key(name):
    """One key for small spelling differences, such as LTD and Limited."""
    words = re.sub(r"[^a-z0-9 ]+", " ", (name or "").lower().replace(".", "")).split()
    kept = [word for word in words if word not in COMPANY_SUFFIXES]
    return "".join(kept or words)


def tidy_name(name):
    """Turn a shouted company name into normal capitals. Short all-capital names stay."""
    name = re.sub(r"\s+", " ", name or "").strip(" .,-")
    if not name.isupper() or len(name) <= 5:
        return name
    small = {"AND": "and", "OF": "of", "FOR": "for", "THE": "the"}
    words = []
    for index, word in enumerate(name.split(" ")):
        if index and word in small:
            words.append(small[word])
        elif len(word) <= 3 and not re.search(r"[AEIOUY]", word) and word not in {"LTD", "NIG"}:
            words.append(word)
        else:
            words.append(word.title())
    return " ".join(words)


def tidy_sentence(text):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text.capitalize() if text.isupper() else text


def normalise(text):
    return re.sub(r"\W+", " ", (text or "").lower()).strip()


def contains_quote(quote, source):
    """True when the quote appears word for word in the source, ignoring case and punctuation."""
    quote = normalise(quote)
    return len(quote) >= 8 and f" {quote} " in f" {normalise(source)} "


def shorten(text, limit):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


def hide_contacts(text):
    """Take out email addresses and phone numbers. The notice itself still shows them."""
    text = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[email]", text)
    return re.sub(r"(?<![\w-])(?:\+|0)\d[\d ()/-]{8,}\d", "[phone]", text)


def looks_like_person(name):
    """Three plain words with no business word in them, such as an individual consultant."""
    words = name.lower().split()
    return (
        len(words) in (2, 3)
        and all(re.fullmatch(r"[a-z.-]+", word) for word in words)
        and not any(part in word for word in words for part in BUSINESS_WORDS)
    )
