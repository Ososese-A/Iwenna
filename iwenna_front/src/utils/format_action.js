const DAY = 24 * 60 * 60 * 1000;

export function shortDate(value) {
  if (!value) return "";
  return new Date(value).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

export function dateTime(value) {
  if (!value) return "";
  return new Date(value).toLocaleString("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function daysLeft(value, now = Date.now()) {
  if (!value) return "";
  const days = Math.floor((new Date(value) - now) / DAY);
  if (days < 0) return "closed";
  if (days === 0) return "closes today";
  if (days === 1) return "1 day left";
  return days > 60 ? `${Math.round(days / 30)} months left` : `${days} days left`;
}

export function money(amount, currency) {
  if (!amount) return "Not given";
  return `${currency} ${Math.round(amount).toLocaleString("en-GB")}`;
}

export const gigabytes = (bytes) => `${(bytes / 1e9).toFixed(1)} GB`;

export function minutesBetween(start, end) {
  const minutes = Math.round((new Date(end) - new Date(start)) / 60000);
  return minutes < 1 ? "under a minute" : `${minutes} min`;
}
