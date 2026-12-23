/** "today", "yesterday", "3 days ago", "2 weeks ago" from a Unix time in seconds. */
export function sinceLabel(timestamp: number | null, now = Date.now() / 1000): string {
  if (timestamp === null) {
    return "No answers yet";
  }

  const days = Math.floor((now - timestamp) / 86_400);

  if (days <= 0) {
    return "Active today";
  }

  if (days === 1) {
    return "Active yesterday";
  }

  if (days < 14) {
    return `Active ${days} days ago`;
  }

  return `Active ${Math.floor(days / 7)} weeks ago`;
}

/** A date and time such as "9 Jan 2027, 14:05" from a Unix time in seconds. */
export function dateTimeLabel(timestamp: number): string {
  const time = new Date(timestamp * 1000).toLocaleTimeString("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
  });
  return `${dateLabel(timestamp)}, ${time}`;
}

/** A date such as "9 Jan 2027" from a Unix time in seconds. */
export function dateLabel(timestamp: number): string {
  return new Date(timestamp * 1000).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}
