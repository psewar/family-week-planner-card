---
status: accepted
date: 2026-12-23
decision-makers: maintainer
---

# Holidays from separate calendars, shown in the day header

## Context and Problem Statement

A week with a public holiday or a school-free day looks like any other week in the planner, so plans made for a
normal working day are easy to miss. Home Assistant already has calendars that know holidays (holiday integrations,
public ICS feeds added as remote calendars). How should the card show them without taking room from the family's own
entries?

## Decision Drivers

* A holiday must be recognisable at a glance, but stay subtle: the family's entries remain the main content.
* No second source of truth: holidays come from the calendars that already hold them.
* Holidays are not edited from the card.
* Several sources (public holidays, school holidays) at once.

## Considered Options

* Holiday calendars named in `holiday_entities`; the name goes into the day header, the column gets a very light
  hatching.
* Show the holiday calendars' events as regular entries in a row of their own (e.g. "Familie").
* Holiday entries in the family calendar itself, marked by a keyword in the title.
* A built-in list of holidays per country in the card.

## Decision Outcome

Chosen option: "holiday calendars in `holiday_entities`, name in the header, light hatching", because it uses the
calendars Home Assistant already provides, keeps the grid for the family's entries and marks the whole day without
adding visual weight.

The card loads the shown week from each holiday calendar through the same REST endpoint as the family calendar. Every
day an event overlaps (all-day events end on their exclusive end date) gets the event's title below the date, several
titles joined with " · ". The day column gets a diagonal hatching at 4,5 % white over the row colour. The mapping of
events to days is a pure function in `src/holidays.js`. If one holiday calendar fails to load, the week is shown
without its names.

### Consequences

* Good, because any calendar works: holiday integrations, ICS feeds, a hand-made local calendar.
* Good, because holidays never mix with the family's editable entries and cannot be moved or deleted by accident.
* Bad, because each holiday calendar costs one extra request per shown week.
* Bad, because a long-running event (e.g. two weeks of school holidays) hatches every day it covers; that is intended,
  but such a calendar may be better left out if only public holidays should stand out.

### Confirmation

`test/holidays.test.mjs` covers the mapping (single day, multi-day clipped to the week, missing end, duplicates,
events outside the week). The development harness `dev/index.html` has a holiday calendar to try header, hatching and
the editor section.

## Pros and Cons of the Options

### Separate entries in a row

* Good, because nothing new is needed in the header.
* Bad, because it takes room in a row meant for people and shows a read-only entry among editable ones.

### Keyword in the family calendar

* Bad, because holidays would have to be typed into the family calendar by hand every year.

### Built-in holiday list

* Bad, because the card would have to know every country and region; Home Assistant already solves this.
