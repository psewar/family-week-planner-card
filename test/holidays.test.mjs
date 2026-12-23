import { test } from "node:test";
import assert from "node:assert/strict";
import { normalizeHolidayEntities, holidaysByDay } from "../src/holidays.js";

const MON = new Date(2026, 11, 21); // Monday, local time

test("normalizeHolidayEntities accepts a string, a list and objects", () => {
  assert.deepEqual(normalizeHolidayEntities(undefined), []);
  assert.deepEqual(normalizeHolidayEntities("calendar.holidays"), ["calendar.holidays"]);
  assert.deepEqual(normalizeHolidayEntities(["calendar.a", { entity: "calendar.b" }, "calendar.a"]), ["calendar.a", "calendar.b"]);
});

test("normalizeHolidayEntities drops entities that are not calendars", () => {
  assert.deepEqual(normalizeHolidayEntities(["todo.x", "", null, "calendar.", " calendar.ok "]), ["calendar.ok"]);
});

test("an all-day holiday marks exactly its day", () => {
  const days = holidaysByDay([{ summary: "Christmas Day", start: { date: "2026-12-25" }, end: { date: "2026-12-26" } }], MON);
  assert.deepEqual(days, [[], [], [], [], ["Christmas Day"], [], []]);
});

test("a multi-day event marks every day it overlaps, clipped to the week", () => {
  const days = holidaysByDay([{ summary: "Winter break", start: { date: "2026-12-19" }, end: { date: "2026-12-24" } }], MON);
  assert.deepEqual(
    days.map((d) => d.length),
    [1, 1, 1, 0, 0, 0, 0]
  );
});

test("an event without an end date counts as one day", () => {
  const days = holidaysByDay([{ summary: "Feast", start: { date: "2026-12-27" } }], MON);
  assert.deepEqual(days[6], ["Feast"]);
});

test("two calendars naming the same day keep both names, duplicates once", () => {
  const days = holidaysByDay(
    [
      { summary: "Christmas Day", start: { date: "2026-12-25" }, end: { date: "2026-12-26" } },
      { summary: "Christmas Day", start: { date: "2026-12-25" }, end: { date: "2026-12-26" } },
      { summary: "School holidays", start: { date: "2026-12-25" }, end: { date: "2026-12-26" } },
    ],
    MON
  );
  assert.deepEqual(days[4], ["Christmas Day", "School holidays"]);
});

test("events outside the week and events without a title are ignored", () => {
  const days = holidaysByDay(
    [
      { summary: "Next week", start: { date: "2026-12-28" }, end: { date: "2026-12-29" } },
      { summary: "  ", start: { date: "2026-12-22" }, end: { date: "2026-12-23" } },
      { summary: "No start" },
    ],
    MON
  );
  assert.deepEqual(days, [[], [], [], [], [], [], []]);
});
