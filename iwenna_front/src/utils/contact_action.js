/** Works out how to reach a company from what was typed: an email address, a phone or neither. */
export function readContact(text, country = "Nigeria") {
  const email = text.match(/[^\s@,;<>]+@[^\s@,;<>]+\.[a-z]{2,}/i)?.[0];
  if (email) return { email };
  const typed = text.replace(/[^\d+]/g, "");
  let digits = typed.replace(/\D/g, "");
  if (digits.length < 9 || digits.length > 15) return {};
  if (typed.startsWith("00")) digits = digits.slice(2);
  // US numbers are usually written without the 1 at the front.
  else if (country === "United States" && digits.length === 10) digits = `1${digits}`;
  else if (!typed.startsWith("+") && country === "Nigeria" && digits.startsWith("0")) {
    digits = `234${digits.slice(1)}`;
  }
  return { phone: digits };
}

export const whatsappLink = (phone, message) =>
  `https://wa.me/${phone}?text=${encodeURIComponent(message)}`;

export const emailLink = (email, subject, message) =>
  `mailto:${encodeURIComponent(email)}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(message)}`;

export function searchLinks(lead) {
  const name = `"${lead.company}"`;
  const google = (words) => `https://www.google.com/search?q=${encodeURIComponent(words)}`;
  return [
    ["Search Google", google(`${name} ${lead.country} phone email contact`)],
    [
      "Look on Google Maps",
      `https://www.google.com/maps/search/${encodeURIComponent(`${lead.company} ${lead.place}`)}`,
    ],
    ["Look on LinkedIn", google(`${name} site:linkedin.com`)],
  ];
}
