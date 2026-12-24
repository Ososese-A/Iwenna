import time

import requests


class Source_Error(Exception):
    """A source could not be read. The message is shown on the Runs screen and in the email."""


class Source_base:
    """
    One public source of leads.

    A subclass sets `name`, `label` and `user_agent`, and writes collect(), which yields leads
    made with make_lead().
    """

    name = ""
    label = ""
    user_agent = "Iwenna/1.0"
    pause = 0.3
    tries = 3

    def __init__(self, contact_email="", last_success=None, known=lambda key: False):
        self.contact_email = contact_email
        self.last_success = last_success
        self.known = known
        self.session = requests.Session()
        self.session.headers["User-Agent"] = self.user_agent

    def collect(self):
        raise NotImplementedError

    def get(self, url, params=None, max_bytes=20_000_000):
        """Fetch one address politely, trying again when the site has a short problem."""
        problem = ""
        for attempt in range(self.tries):
            time.sleep(self.pause + attempt * 2)
            try:
                with self.session.get(url, params=params, timeout=(10, 60), stream=True) as answer:
                    if answer.status_code == 429 or answer.status_code >= 500:
                        problem = f"answered {answer.status_code}"
                        continue
                    if answer.status_code != 200:
                        raise Source_Error(f"{self.label} answered {answer.status_code}.")
                    body = bytearray()
                    for chunk in answer.iter_content(65536):
                        body += chunk
                        if len(body) > max_bytes:
                            raise Source_Error(f"{self.label} sent a file that is too large.")
                    return bytes(body)
            except requests.RequestException as error:
                problem = type(error).__name__
        raise Source_Error(f"{self.label} did not answer after {self.tries} tries ({problem}).")

    def make_lead(self, **fields):
        lead = {
            "source": self.name,
            "source_label": self.label,
            "status": "open",
            "company": "",
            "company_key": "",
            "website": "",
            "country": "",
            "place": "",
            "title": "",
            "project": "",
            "signal": "",
            "text": "",
            "reference": "",
            "group": "",
            "notice_type": "",
            "signal_date": None,
            "ends_at": None,
            "amount": None,
            "currency": "",
        }
        unknown = set(fields) - set(lead) - {"key", "kind", "source_url"}
        if unknown:
            raise ValueError(f"Unknown lead fields: {sorted(unknown)}")
        return {**lead, **fields}
