/**
 * Holiday calendars: which days of the shown week are holidays, and what they are called.
 * Pure functions (no DOM, no Home Assistant) so they can be tested with `node --test`.
 */

/**
 * Normalise the `holiday_entities` option to a list of unique calendar entity ids.
 * Accepts a single id, a list of ids, or a list of `{ entity }` objects; anything that is not a
 * `calendar.*` id is dropped.
 */
export function normalizeHolidayEntities(raw) {
  const list = raw == null ? [] : Array.isArray(raw) ? raw : [raw];
  const out = [];
  for (const item of list) {
    const id = String((item && typeof item === "object" ? item.entity : item) || "").trim();
    if (id.startsWith("calendar.") && id.length > "calendar.".length && !out.includes(id)) out.push(id);
  }
  return out;
}

// "YYYY-MM-DD" is a local date (all-day events); anything else is an ISO timestamp.
function toLocal(str) {
  if (/^\d{4}-\d{2}-\d{2}$/.test(str)) {
    const [y, m, d] = str.split("-").map(Number);
    return new Date(y, m - 1, d);
  }
  return new Date(str);
}

function dayStart(weekStart, i) {
  return new Date(weekStart.getFullYear(), weekStart.getMonth(), weekStart.getDate() + i);
}

/**
 * Map events of one or more holiday calendars onto the 7 days of a week.
 * `events` are Home Assistant calendar events ({summary, start:{date|dateTime}, end:{...}}).
 * Returns an array of 7 lists of names (Monday first). An event marks every day it overlaps;
 * all-day events end on their exclusive end date. Names are trimmed and de-duplicated per day.
 */
export function holidaysByDay(events, weekStart) {
  const days = [...Array(7)].map(() => []);
  for (const ev of events || []) {
    const name = String((ev && ev.summary) || "").trim();
    const sRaw = ev && ev.start && (ev.start.date || ev.start.dateTime);
    if (!name || !sRaw) continue;
    const eRaw = ev.end && (ev.end.date || ev.end.dateTime);
    const s = toLocal(sRaw);
    let e = eRaw ? toLocal(eRaw) : null;
    if (!e || !(e > s)) e = new Date(s.getFullYear(), s.getMonth(), s.getDate() + 1);
    for (let i = 0; i < 7; i++) {
      if (s < dayStart(weekStart, i + 1) && e > dayStart(weekStart, i) && !days[i].includes(name)) days[i].push(name);
    }
  }
  return days;
}
