<script setup>
import { computed, ref } from "vue";
import { useMedication } from "../../composables/useMedication";

/* Medication records — connect to Firebase when ready. */
const { doseLogs, intakeLoading, intakeError } = useMedication();
const doseRecords = computed(() =>
  doseLogs.value
    .filter(
      (r) =>
        ["taken", "taken_late", "missed"].includes(r.status) &&
        /^\d{4}-\d{2}-\d{2}$/.test(r.date) &&
        /^([01]\d|2[0-3]):[0-5]\d$/.test(r.scheduledTime),
    )
    .map((r) => ({
      ...r,
      med: r.medicationName || "Medication",
      time: r.scheduledTime,
    })),
);
const isTaken = (r) => r.status === "taken" || r.status === "taken_late";
const labels = { taken: "Taken", taken_late: "Taken Late", missed: "Missed" };
function recordedTime(r) {
  const d = r.updatedAt?.toDate?.();
  return d ? d.toLocaleString("en-GB") : "Not available";
}

/* Timezone-safe local date formatter: always builds YYYY-MM-DD from
   local-time components, never from UTC (toISOString) values. */
function localDate(d = new Date()) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

/* ---------- Overview: calendar period filter ---------- */

const TODAY = localDate();

const periodType = ref("daily"); // 'daily' | 'weekly' | 'monthly'
const periodAnchor = ref(TODAY); // any date inside the selected period

const periodTypeOptions = [
  { value: "daily", label: "Daily" },
  { value: "weekly", label: "Weekly" },
  { value: "monthly", label: "Monthly" },
];

const monthOptions = [
  { value: 1, label: "January" },
  { value: 2, label: "February" },
  { value: 3, label: "March" },
  { value: 4, label: "April" },
  { value: 5, label: "May" },
  { value: 6, label: "June" },
  { value: 7, label: "July" },
  { value: 8, label: "August" },
  { value: 9, label: "September" },
  { value: 10, label: "October" },
  { value: 11, label: "November" },
  { value: 12, label: "December" },
];

// Years offered in the monthly selector, up to the current year.
const yearOptions = computed(() => {
  const currentYear = Number(TODAY.slice(0, 4));
  const years = [];
  for (let y = currentYear - 3; y <= currentYear; y++) years.push(y);
  return years;
});

// Picker state, kept in sync with the navigation anchor.
const pickerOpen = ref(false);
const pickerYear = ref(Number(TODAY.slice(0, 4)));
const pickerMonth = ref(Number(TODAY.slice(5, 7)));
const currentYear = Number(TODAY.slice(0, 4));

const pickerAnchorYear = computed(() => Number(periodAnchor.value.slice(0, 4)));
const pickerAnchorMonth = computed(() =>
  Number(periodAnchor.value.slice(5, 7)),
);

function togglePicker() {
  pickerOpen.value = !pickerOpen.value;
  // Start browsing from the period currently shown.
  pickerYear.value = pickerAnchorYear.value;
  pickerMonth.value = pickerAnchorMonth.value;
}

function pickDate(date) {
  periodAnchor.value = date;
  pickerOpen.value = false;
}

function pickWeek(week) {
  // Anchor to the Monday so the week resolves consistently.
  periodAnchor.value = week.start;
  pickerOpen.value = false;
}

function pickMonth(month, year) {
  // Anchor to day 1 so month navigation never drifts.
  periodAnchor.value = `${year}-${String(month).padStart(2, "0")}-01`;
  pickerOpen.value = false;
}

// A month is future when it starts after today (calendar-date comparison).
function isMonthInFuture(year, month) {
  const monthStart = `${year}-${String(month).padStart(2, "0")}-01`;
  const { start } = overviewRange.value;
  const anchorStart = `${year}-${String(month).padStart(2, "0")}`;
  return monthStart > TODAY && anchorStart !== start.slice(0, 7);
}

// A date is future when it is after today (calendar-date comparison).
function isDateInFuture(date) {
  return date > TODAY;
}

function isDateSelected(date) {
  return (
    periodType.value === "daily" && isSameCalendarDate(date, periodAnchor.value)
  );
}

/* ---------- Daily picker: month grid ---------- */

const pickerWeekdayLabels = ["M", "T", "W", "T", "F", "S", "S"];

// Calendar grid (Mondays first) for the picker's browsed month.
const pickerCalendar = computed(() => {
  const first = new Date(pickerYear.value, pickerMonth.value - 1, 1);
  const grid = [];
  const cursor = new Date(first);
  cursor.setDate(cursor.getDate() - ((cursor.getDay() + 6) % 7)); // back to Monday

  for (let i = 0; i < 42; i++) {
    const iso = localDate(cursor);
    grid.push({
      date: iso,
      day: cursor.getDate(),
      outside: cursor.getMonth() !== pickerMonth.value - 1,
    });
    cursor.setDate(cursor.getDate() + 1);
  }
  return grid;
});

function shiftPickerMonth(direction) {
  const first = new Date(pickerYear.value, pickerMonth.value - 1, 1);
  first.setMonth(first.getMonth() + direction);
  pickerYear.value = first.getFullYear();
  pickerMonth.value = first.getMonth() + 1;
}

const pickerMonthTitle = computed(() =>
  new Date(pickerYear.value, pickerMonth.value - 1, 1).toLocaleDateString(
    "en-GB",
    { month: "short", year: "numeric" },
  ),
);

/* ---------- Weekly picker: weekly calendar ---------- */

// Weekly calendar built from the month grid: each row is one
// Monday–Sunday week; selecting any date selects the whole row.
const pickerWeeks = computed(() => {
  const cells = pickerCalendar.value;
  const weeks = [];
  for (let i = 0; i < cells.length; i += 7) {
    const days = cells.slice(i, i + 7);
    if (days.every((day) => day.outside)) continue;

    const start = days[0].date;
    const end = days[6].date;
    weeks.push({
      start,
      end,
      days,
      current: start <= TODAY && TODAY <= end,
    });
  }
  return weeks;
});

function isWeekSelected(week) {
  return week.start === overviewRange.value.start;
}

// Resolve the anchored period to concrete [start, end] dates.
const overviewRange = computed(() => {
  const anchor = new Date(periodAnchor.value + "T00:00:00");
  const iso = (d) => localDate(d);

  if (periodType.value === "daily") {
    return { start: periodAnchor.value, end: periodAnchor.value };
  }

  if (periodType.value === "weekly") {
    const start = new Date(anchor);
    start.setDate(start.getDate() - ((start.getDay() + 6) % 7)); // Monday
    const end = new Date(start);
    end.setDate(end.getDate() + 6); // Sunday
    return { start: iso(start), end: iso(end) };
  }

  // monthly: first to last day of the selected month
  return {
    start: iso(new Date(anchor.getFullYear(), anchor.getMonth(), 1)),
    end: iso(new Date(anchor.getFullYear(), anchor.getMonth() + 1, 0)),
  };
});

// Human-readable label for the period, e.g. "Today" or "Dec 2026".
const periodLabel = computed(() => {
  const { start, end } = overviewRange.value;
  const fmt = (dateStr, opts) =>
    new Date(dateStr + "T00:00:00").toLocaleDateString("en-GB", opts);

  if (periodType.value === "daily") {
    return start === TODAY
      ? "Today"
      : fmt(start, { weekday: "short", day: "numeric", month: "short" });
  }
  if (periodType.value === "weekly") {
    const sameMonth = start.slice(0, 7) === end.slice(0, 7);
    const from = fmt(start, {
      day: "numeric",
      month: sameMonth ? undefined : "short",
    });
    const to = fmt(end, { day: "numeric", month: "short" });
    return `${from} – ${to}`;
  }
  // monthly
  return fmt(start, { month: "short", year: "numeric" });
});

// Calendar-date comparison: compare YYYY-MM-DD strings, never timestamps.
function isSameCalendarDate(a, b) {
  return a.slice(0, 10) === b.slice(0, 10);
}

// The next arrow is disabled only when viewing the current calendar period.
// Compares calendar dates (YYYY-MM-DD), never timestamps.
const canGoNext = computed(() => {
  const { start, end } = overviewRange.value;
  return !(TODAY >= start && TODAY <= end);
});

function shiftPeriod(direction) {
  const anchor = new Date(periodAnchor.value + "T00:00:00");
  const iso = (d) => localDate(d);

  if (periodType.value === "daily") {
    anchor.setDate(anchor.getDate() + direction);
    periodAnchor.value = iso(anchor) > TODAY ? TODAY : iso(anchor);
  } else if (periodType.value === "weekly") {
    anchor.setDate(anchor.getDate() + direction * 7);
    periodAnchor.value = iso(anchor) > TODAY ? TODAY : iso(anchor);
  } else {
    // Monthly: work from day 1 to avoid month-length drift, and clamp
    // the day when returning to a shorter month.
    const day = anchor.getDate();
    anchor.setDate(1);
    anchor.setMonth(anchor.getMonth() + direction);
    const daysInMonth = new Date(
      anchor.getFullYear(),
      anchor.getMonth() + 1,
      0,
    ).getDate();
    anchor.setDate(Math.min(day, daysInMonth));
    periodAnchor.value = iso(anchor) > TODAY ? TODAY : iso(anchor);
  }
}

/* ---------- Shared filters ---------- */

const selectedMed = ref("all"); // 'all' | medication name
const historyFilter = ref("all"); // 'all' | 'taken' | 'missed'

const medicationOptions = computed(() => [
  { value: "all", label: "All Medications" },
  ...[...new Set(doseRecords.value.map((r) => r.med))].map((med) => ({
    value: med,
    label: med,
  })),
]);

// Overview records: selected calendar period + medication.
const overviewRecords = computed(() => {
  const { start, end } = overviewRange.value;

  return doseRecords.value.filter(
    (r) =>
      r.date >= start &&
      r.date <= end &&
      (selectedMed.value === "all" || r.med === selectedMed.value),
  );
});

// Intake history records: global period + medication.
const intakeRecords = computed(() => {
  const { start, end } = overviewRange.value;

  return doseRecords.value.filter(
    (r) =>
      r.date >= start &&
      r.date <= end &&
      (selectedMed.value === "all" || r.med === selectedMed.value),
  );
});

// Records that have a final outcome (upcoming doses excluded from stats).
const scoredRecords = computed(() =>
  overviewRecords.value.filter((r) => r.status !== "upcoming"),
);

/* ---------- Summary statistics ---------- */

const takenCount = computed(
  () => scoredRecords.value.filter((r) => isTaken(r)).length,
);
const lateCount = computed(
  () => scoredRecords.value.filter((r) => r.status === "taken_late").length,
);
const missedCount = computed(
  () => scoredRecords.value.filter((r) => r.status === "missed").length,
);
const totalCount = computed(() => scoredRecords.value.length);

const adherencePercent = computed(() =>
  totalCount.value
    ? Math.round((takenCount.value / totalCount.value) * 100)
    : 0,
);

/* ---------- Donut chart geometry ---------- */

const circumference = 2 * Math.PI * 50;
const dashOffset = computed(
  () => circumference * (1 - adherencePercent.value / 100),
);

/* ---------- Bar chart data ---------- */

// Chart granularity per overview period type.
const barGranularity = computed(() => {
  if (periodType.value === "daily") return "time";
  if (periodType.value === "weekly") return "day";
  return "week";
});

const barChart = computed(() => {
  const { start, end } = overviewRange.value;
  const granularity = barGranularity.value;
  const groups = new Map();

  if (granularity === "time") {
    // Single day: group by scheduled medication time.
    for (const record of scoredRecords.value) {
      if (!groups.has(record.time)) {
        groups.set(record.time, {
          key: record.time,
          taken: 0,
          taken_late: 0,
          missed: 0,
        });
      }
      groups.get(record.time)[record.status]++;
    }
  } else if (granularity === "day") {
    // Calendar week: one group per day, Monday to Sunday.
    for (const record of scoredRecords.value) {
      if (!groups.has(record.date)) {
        groups.set(record.date, {
          key: record.date,
          taken: 0,
          taken_late: 0,
          missed: 0,
        });
      }
      groups.get(record.date)[record.status]++;
    }
  } else if (granularity === "week") {
    // Calendar month: one group per week (Monday start).
    for (const record of scoredRecords.value) {
      const key = weekStart(record.date);
      if (!groups.has(key)) {
        groups.set(key, { key, taken: 0, taken_late: 0, missed: 0 });
      }
      groups.get(key)[record.status]++;
    }
  } else {
    // Calendar year: one group per month.
    for (const record of scoredRecords.value) {
      const key = record.date.slice(0, 7);
      if (!groups.has(key)) {
        groups.set(key, { key, taken: 0, taken_late: 0, missed: 0 });
      }
      groups.get(key)[record.status]++;
    }
  }

  // Fill in empty groups so the axis shows the full calendar period.
  const entries = [];
  const iso = (d) => localDate(d);

  if (granularity === "time") {
    entries.push(
      ...[...groups.values()].sort((a, b) => a.key.localeCompare(b.key)),
    );
  } else if (granularity === "day") {
    const cursor = new Date(start + "T00:00:00");
    const last = new Date(end + "T00:00:00");
    while (cursor <= last) {
      const key = iso(cursor);
      entries.push(
        groups.get(key) || { key, taken: 0, taken_late: 0, missed: 0 },
      );
      cursor.setDate(cursor.getDate() + 1);
    }
  } else if (granularity === "week") {
    const cursor = new Date(weekStart(start) + "T00:00:00");
    const last = new Date(end + "T00:00:00");
    while (cursor <= last) {
      const key = iso(cursor);
      entries.push(
        groups.get(key) || { key, taken: 0, taken_late: 0, missed: 0 },
      );
      cursor.setDate(cursor.getDate() + 7);
    }
  } else {
    const year = Number(start.slice(0, 4));
    for (let month = 1; month <= 12; month++) {
      const key = `${year}-${String(month).padStart(2, "0")}`;
      entries.push(
        groups.get(key) || { key, taken: 0, taken_late: 0, missed: 0 },
      );
    }
  }

  // Y-axis: whole-number steps scaled to the largest group total.
  const peak = Math.max(
    1,
    ...entries.map((g) => Math.max(g.taken + g.taken_late, g.missed)),
  );
  const yStep = Math.max(1, Math.ceil(peak / 4));
  const yMax = yStep * Math.ceil(peak / yStep);

  return {
    entries: entries.map((group) => ({
      ...group,
      label: barLabel(group.key),
      takenHeight: ((group.taken + group.taken_late) / yMax) * 100,
      lateShare:
        group.taken + group.taken_late
          ? (group.taken_late / (group.taken + group.taken_late)) * 100
          : 0,
      missedHeight: Math.round((group.missed / yMax) * 100),
    })),
    yMax,
    yStep,
  };
});

// Adaptive X-axis label spacing: thin out labels when groups get narrow.
const labelEvery = computed(() => {
  const count = barChart.value.entries.length;
  if (count <= 8) return 1;
  if (count <= 14) return 2;
  if (count <= 22) return 3;
  return 5;
});

// Y-axis tick values, from yMax down to 0 in whole-number steps.
const yTicks = computed(() => {
  const { yMax, yStep } = barChart.value;
  const ticks = [];
  for (let value = yMax; value > 0; value -= yStep) ticks.push(value);
  ticks.push(0);
  return ticks;
});

const chartAriaLabel = computed(() => {
  const granularityText = {
    time: "by scheduled time",
    day: "by day",
    week: "by week",
    month: "by month",
  }[barGranularity.value];
  return `Taken, taken late and missed doses ${granularityText} for ${periodLabel.value}`;
});

function barLabel(key) {
  const granularity = barGranularity.value;

  if (granularity === "time") {
    // Scheduled medication time, e.g. "8AM".
    const [hour] = key.split(":").map(Number);
    return `${hour % 12 || 12}${hour >= 12 ? "PM" : "AM"}`;
  }
  if (granularity === "day") {
    // Weekday labels.
    return new Date(key + "T00:00:00").toLocaleDateString("en-GB", {
      weekday: "short",
    });
  }
  if (granularity === "week") {
    // Weekly labels from the Monday, e.g. "24 Nov".
    return new Date(key + "T00:00:00").toLocaleDateString("en-GB", {
      day: "numeric",
      month: "short",
    });
  }
  // Monthly labels, e.g. "Nov".
  return new Date(key + "-01T00:00:00").toLocaleDateString("en-GB", {
    month: "short",
  });
}

// Monday of the week containing the given date.
function weekStart(date) {
  const d = new Date(date + "T00:00:00");
  const day = (d.getDay() + 6) % 7; // Monday = 0
  d.setDate(d.getDate() - day);
  return localDate(d);
}

/* ---------- Intake history grouped by date ---------- */

const groupedHistory = computed(() => {
  let records = intakeRecords.value;

  if (historyFilter.value !== "all") {
    records = records.filter((r) => r.status === historyFilter.value);
  }

  const groups = new Map();
  for (const record of records) {
    if (!groups.has(record.date)) groups.set(record.date, []);
    groups.get(record.date).push(record);
  }

  return [...groups.entries()]
    .sort((a, b) => b[0].localeCompare(a[0]))
    .map(([date, doses]) => ({
      date,
      heading:
        date === TODAY
          ? "Today"
          : new Date(date + "T00:00:00").toLocaleDateString("en-GB", {
              weekday: "short",
              day: "numeric",
              month: "short",
            }),
      doses: [...doses].sort((a, b) => a.time.localeCompare(b.time)),
    }));
});

/* ---------- Helpers ---------- */

function formatTime(time) {
  const [hour, minute] = time.split(":").map(Number);
  return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${
    hour >= 12 ? "PM" : "AM"
  }`;
}
</script>

<template>
  <section class="tab-page">
    <h1>Medication History</h1>
    <p class="page-description">Review your recorded medication intake.</p>

    <!-- Overview period filter -->
    <div class="filter-bar">
      <div
        class="period-type-tabs"
        role="tablist"
        aria-label="Select period type"
      >
        <button
          v-for="option in periodTypeOptions"
          :key="option.value"
          type="button"
          role="tab"
          class="period-type-tab"
          :class="{ active: periodType === option.value }"
          :aria-selected="periodType === option.value"
          @click="
            periodType = option.value;
            periodAnchor = TODAY;
          "
        >
          {{ option.label }}
        </button>
      </div>

      <!-- Period navigation -->
      <div class="period-nav">
        <button
          type="button"
          class="nav-arrow"
          aria-label="Previous period"
          @click="shiftPeriod(-1)"
        >
          <svg
            width="18"
            height="18"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2.5"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="m15 18-6-6 6-6" />
          </svg>
        </button>

        <!-- Clickable label opens the month/year picker -->
        <button
          type="button"
          class="period-label"
          aria-live="polite"
          :aria-expanded="pickerOpen"
          aria-haspopup="dialog"
          @click="togglePicker"
        >
          {{ periodLabel }}
          <svg
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2.5"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
            :class="{ rotated: pickerOpen }"
          >
            <path d="m6 9 6 6 6-6" />
          </svg>
        </button>

        <button
          type="button"
          class="nav-arrow"
          aria-label="Next period"
          :disabled="!canGoNext"
          @click="shiftPeriod(1)"
        >
          <svg
            width="18"
            height="18"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2.5"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="m9 18 6-6-6-6" />
          </svg>
        </button>

        <!-- Period picker popover (changes with period type) -->
        <div
          v-if="pickerOpen"
          class="picker-popover"
          role="dialog"
          :aria-label="`Pick a ${periodType === 'daily' ? 'date' : periodType === 'weekly' ? 'week' : 'month and year'}`"
        >
          <!-- DAILY: calendar -->
          <template v-if="periodType === 'daily'">
            <div class="picker-head">
              <button
                type="button"
                class="picker-year-arrow"
                aria-label="Previous month"
                @click="shiftPickerMonth(-1)"
              >
                <svg
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <path d="m15 18-6-6 6-6" />
                </svg>
              </button>

              <strong>{{ pickerMonthTitle }}</strong>

              <button
                type="button"
                class="picker-year-arrow"
                aria-label="Next month"
                :disabled="
                  pickerYear >= currentYear &&
                  pickerMonth === Number(TODAY.slice(5, 7))
                "
                @click="shiftPickerMonth(1)"
              >
                <svg
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <path d="m9 18 6-6-6-6" />
                </svg>
              </button>
            </div>

            <div class="calendar-grid" aria-label="Select a date">
              <span
                v-for="(label, index) in pickerWeekdayLabels"
                :key="index"
                class="calendar-weekday"
                aria-hidden="true"
              >
                {{ label }}
              </span>

              <button
                v-for="cell in pickerCalendar"
                :key="cell.date"
                type="button"
                class="calendar-day"
                :class="{
                  outside: cell.outside,
                  selected: isDateSelected(cell.date),
                  future: isDateInFuture(cell.date),
                }"
                :aria-selected="isDateSelected(cell.date)"
                :disabled="isDateInFuture(cell.date)"
                :aria-label="cell.date"
                @click="pickDate(cell.date)"
              >
                {{ cell.day }}
              </button>
            </div>
          </template>

          <!-- WEEKLY: weekly calendar, select whole Monday–Sunday rows -->
          <template v-else-if="periodType === 'weekly'">
            <div class="picker-head">
              <button
                type="button"
                class="picker-year-arrow"
                aria-label="Previous month"
                @click="shiftPickerMonth(-1)"
              >
                <svg
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <path d="m15 18-6-6 6-6" />
                </svg>
              </button>

              <strong>{{ pickerMonthTitle }}</strong>

              <button
                type="button"
                class="picker-year-arrow"
                aria-label="Next month"
                :disabled="
                  isMonthInFuture(pickerYear, pickerMonth + 1) ||
                  (pickerYear === currentYear &&
                    pickerMonth >= Number(TODAY.slice(5, 7)))
                "
                @click="shiftPickerMonth(1)"
              >
                <svg
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <path d="m9 18 6-6-6-6" />
                </svg>
              </button>
            </div>

            <div class="weekly-calendar">
              <div class="calendar-grid">
                <span
                  v-for="(label, index) in pickerWeekdayLabels"
                  :key="index"
                  class="calendar-weekday"
                  aria-hidden="true"
                >
                  {{ label }}
                </span>
              </div>

              <button
                v-for="week in pickerWeeks"
                :key="week.start"
                type="button"
                class="weekly-row calendar-grid"
                :class="{ selected: isWeekSelected(week) }"
                :disabled="week.start > TODAY"
                :aria-pressed="isWeekSelected(week)"
                :aria-label="`Week ${week.start} to ${week.end}`"
                @click="pickWeek(week)"
              >
                <span
                  v-for="day in week.days"
                  :key="day.date"
                  :class="{ outside: day.outside }"
                >
                  {{ day.day }}
                </span>
              </button>
            </div>
          </template>

          <!-- MONTHLY: months and years -->
          <template v-else>
            <div class="picker-head">
              <button
                type="button"
                class="picker-year-arrow"
                aria-label="Show earlier years"
                @click="pickerYear--"
              >
                <svg
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <path d="m15 18-6-6 6-6" />
                </svg>
              </button>

              <strong>{{ pickerYear }}</strong>

              <button
                type="button"
                class="picker-year-arrow"
                aria-label="Show later years"
                :disabled="pickerYear >= currentYear"
                @click="pickerYear++"
              >
                <svg
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <path d="m9 18 6-6-6-6" />
                </svg>
              </button>
            </div>

            <div class="picker-grid" role="listbox" aria-label="Select month">
              <button
                v-for="option in monthOptions"
                :key="option.value"
                type="button"
                role="option"
                class="picker-month"
                :class="{
                  selected:
                    pickerYear === pickerAnchorYear &&
                    option.value === pickerAnchorMonth,
                  future: isMonthInFuture(pickerYear, option.value),
                }"
                :aria-selected="
                  pickerYear === pickerAnchorYear &&
                  option.value === pickerAnchorMonth
                "
                :disabled="isMonthInFuture(pickerYear, option.value)"
                @click="pickMonth(option.value, pickerYear)"
              >
                {{ option.label.slice(0, 3) }}
              </button>
            </div>
          </template>
        </div>
      </div>

      <!-- Shared medication filter -->
      <div class="med-select">
        <label class="visually-hidden" for="med-filter">
          Filter by medication
        </label>
        <select id="med-filter" v-model="selectedMed">
          <option
            v-for="option in medicationOptions"
            :key="option.value"
            :value="option.value"
          >
            {{ option.label }}
          </option>
        </select>
      </div>
    </div>

    <!-- Adherence donut -->
    <div class="adherence-card">
      <div class="donut">
        <svg
          viewBox="0 0 120 120"
          role="img"
          :aria-label="
            totalCount
              ? `Recorded doses taken ${adherencePercent} percent`
              : 'No recorded doses'
          "
        >
          <circle
            cx="60"
            cy="60"
            r="50"
            fill="none"
            stroke="var(--lavender)"
            stroke-width="12"
          />
          <circle
            v-if="adherencePercent > 0"
            class="donut-ring"
            cx="60"
            cy="60"
            r="50"
            fill="none"
            stroke="var(--primary)"
            stroke-width="12"
            stroke-linecap="round"
            :stroke-dasharray="circumference"
            :stroke-dashoffset="dashOffset"
            transform="rotate(-90 60 60)"
          />
          <text x="60" y="58" text-anchor="middle" class="donut-number">
            {{ totalCount ? adherencePercent + "%" : "—" }}
          </text>
          <text x="60" y="76" text-anchor="middle" class="donut-label">
            recorded taken
          </text>
        </svg>
      </div>
      <p v-if="totalCount" class="adherence-note">
        You took <strong>{{ takenCount }}</strong> of
        <strong>{{ totalCount }}</strong> recorded
        {{ totalCount === 1 ? "dose" : "doses" }}.
      </p>
    </div>

    <!-- Summary cards -->
    <div class="summary-row">
      <div class="summary-card taken">
        <span class="summary-number">{{ takenCount - lateCount }}</span>
        <span class="summary-label">Taken</span>
      </div>
      <div class="summary-card late">
        <span class="summary-number">{{ lateCount }}</span
        ><span class="summary-label">Taken Late</span>
      </div>
      <div class="summary-card missed">
        <span class="summary-number">{{ missedCount }}</span>
        <span class="summary-label">Missed</span>
      </div>
      <div class="summary-card total">
        <span class="summary-number">{{ totalCount }}</span>
        <span class="summary-label">Recorded Doses</span>
      </div>
    </div>

    <!-- Bar chart: taken vs missed -->
    <div class="chart-card">
      <h2>
        {{
          {
            time: "By Time",
            day: "By Day",
            week: "By Week",
            month: "By Month",
          }[barGranularity]
        }}
      </h2>

      <div class="chart-body">
        <!-- Y-axis ticks -->
        <div class="y-axis" :aria-hidden="true">
          <span v-for="tick in yTicks" :key="tick" class="y-tick">
            {{ tick }}
          </span>
        </div>

        <div class="chart-scroll" tabindex="0" aria-label="Scrollable chart">
          <div
            :style="{
              minWidth: Math.max(0, barChart.entries.length * 52) + 'px',
            }"
            class="bar-chart"
            role="img"
            :aria-label="chartAriaLabel"
          >
            <div
              v-for="(group, index) in barChart.entries"
              :key="group.key"
              class="bar-group"
            >
              <div class="bar-pair">
                <div class="bar-col">
                  <div
                    class="bar stacked-bar"
                    :style="{ height: group.takenHeight + '%' }"
                    :title="`Taken: ${group.taken}, Taken Late: ${group.taken_late}`"
                  >
                    <div
                      v-if="group.taken_late > 0"
                      class="late-segment"
                      :class="{ 'single-segment': !group.taken }"
                      :style="{ height: group.lateShare + '%' }"
                    ></div>
                    <div
                      v-if="group.taken > 0"
                      class="taken-segment"
                      :class="{ 'single-segment': !group.taken_late }"
                      :style="{ height: 100 - group.lateShare + '%' }"
                    ></div>
                    <span
                      v-if="group.taken + group.taken_late"
                      class="bar-value"
                      >{{ group.taken + group.taken_late }}</span
                    >
                  </div>
                </div>
                <div class="bar-col">
                  <div
                    class="bar missed-bar"
                    :style="{ height: group.missedHeight + '%' }"
                  >
                    <span v-if="group.missed" class="bar-value">{{
                      group.missed
                    }}</span>
                  </div>
                </div>
              </div>
              <p class="bar-label">
                {{ group.label }}
              </p>
            </div>
          </div>
        </div>
      </div>

      <div class="chart-legend">
        <span class="legend-item">
          <span class="legend-dot taken-dot" aria-hidden="true"></span> Taken
        </span>
        <span class="legend-item">
          <span class="legend-dot late-dot" aria-hidden="true"></span> Taken
          Late
        </span>
        <span class="legend-item">
          <span class="legend-dot missed-dot" aria-hidden="true"></span> Missed
        </span>
      </div>
    </div>

    <!-- Intake history -->
    <div class="history-section">
      <div class="section-head">
        <h2>Intake History</h2>
        <div class="history-tabs" role="tablist" aria-label="Filter history">
          <button
            v-for="option in ['all', 'taken', 'taken_late', 'missed']"
            :key="option"
            type="button"
            role="tab"
            class="history-tab"
            :class="{ active: historyFilter === option }"
            :aria-selected="historyFilter === option"
            @click="historyFilter = option"
          >
            {{ labels[option] || "All" }}
          </button>
        </div>
      </div>

      <p class="history-scope-note">Showing records for {{ periodLabel }}.</p>

      <p v-if="intakeLoading" class="empty-note">Loading records…</p>
      <p v-else-if="intakeError" class="empty-note" role="alert">
        {{ intakeError }}
      </p>
      <p v-else-if="!groupedHistory.length" class="empty-note">
        No medication records yet.
      </p>

      <div v-for="group in groupedHistory" :key="group.date" class="date-group">
        <h3 class="date-heading">{{ group.heading }}</h3>

        <article
          v-for="dose in group.doses"
          :key="dose.id"
          class="history-card"
        >
          <div class="history-icon" :class="dose.status" aria-hidden="true">
            <svg
              width="23"
              height="23"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <g transform="rotate(45 12 12)">
                <rect x="7" y="2" width="10" height="20" rx="5" />
                <path d="M7 12h10" />
              </g>
            </svg>
          </div>

          <div class="history-details">
            <div class="history-name">
              <h4>{{ dose.med }}</h4>
              <span class="status-badge" :class="'badge-' + dose.status">{{
                labels[dose.status]
              }}</span>
            </div>
            <p>{{ dose.dosage }}</p>
            <p>Scheduled: {{ formatTime(dose.time) }}</p>
          </div>
        </article>
      </div>
    </div>
  </section>
</template>

<style scoped>
/* ---------- Page ---------- */

.tab-page {
  box-sizing: border-box;
  width: 100%;
  min-width: 0;
  padding: 16px;
}

.tab-page h1 {
  margin: 0 0 10px;
  font-size: 23px;
  color: var(--text);
}

.page-description {
  margin-bottom: 18px;
  font-size: 13px;
  color: var(--muted);
}

/* ---------- Filters ---------- */

.filter-bar {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 18px;
}

.period-type-tabs {
  display: flex;
  gap: 6px;
}

.period-type-tab {
  flex: 1;
  min-height: 40px;
  padding: 8px 4px;
  border: 1.5px solid var(--border);
  border-radius: 10px;
  background: white;
  color: var(--muted);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: 0.15s ease;
}

.period-type-tab.active {
  border-color: var(--primary);
  background: var(--lavender);
  color: var(--primary-dark);
  font-weight: 600;
}

.period-nav {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 6px 8px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: white;
}

.nav-arrow {
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 10px;
  background: var(--lavender);
  color: var(--primary-dark);
  cursor: pointer;
  transition: 0.15s ease;
}

.nav-arrow:hover:not(:disabled) {
  background: #dcc8f3;
}

.nav-arrow:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

/* Clickable period label + picker */

.period-label {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 44px;
  border: none;
  border-radius: 10px;
  background: transparent;
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
  cursor: pointer;
  transition: 0.15s ease;
}

.period-label:hover {
  background: var(--lavender);
}

.period-label svg {
  transition: transform 0.2s ease;
  color: var(--muted);
}

.period-label svg.rotated {
  transform: rotate(180deg);
}

.picker-popover {
  position: absolute;
  top: calc(100% + 6px);
  left: 50%;
  transform: translateX(-50%);
  z-index: 30;
  width: min(260px, 100%);
  padding: 14px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: white;
  box-shadow: 0 10px 30px rgba(112, 66, 173, 0.18);
}

.picker-head {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  margin-bottom: 12px;
}

.picker-head strong {
  flex: 1;
  text-align: center;
  font-size: 15px;
  color: var(--text);
}

.picker-year-arrow {
  width: 34px;
  height: 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 9px;
  background: var(--lavender);
  color: var(--primary-dark);
  cursor: pointer;
  transition: 0.15s ease;
}

.picker-year-arrow:hover:not(:disabled) {
  background: #dcc8f3;
}

.picker-year-arrow:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.picker-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}

.picker-month {
  min-height: 44px;
  border: 1.5px solid var(--border);
  border-radius: 10px;
  background: white;
  color: var(--text);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: 0.15s ease;
}

.picker-month:hover:not(:disabled) {
  border-color: var(--primary);
  background: var(--lavender);
}

.picker-month.selected {
  border-color: var(--primary);
  background: var(--primary);
  color: white;
  font-weight: 600;
}

.picker-month:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* Daily picker: calendar grid */

.calendar-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 4px;
}

.calendar-weekday {
  text-align: center;
  font-size: 10px;
  font-weight: 700;
  color: var(--muted);
  padding-bottom: 4px;
}

.calendar-day {
  min-height: 38px;
  border: none;
  border-radius: 9px;
  background: transparent;
  color: var(--text);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: 0.15s ease;
}

.calendar-day:hover:not(:disabled):not(.selected) {
  background: var(--lavender);
}

.calendar-day.selected {
  background: var(--primary);
  color: white;
  font-weight: 700;
}

.calendar-day.future {
  color: #c4bcdc;
  cursor: not-allowed;
}

.calendar-day.outside {
  color: #b9aed0;
}

/* Weekly picker: weekly calendar */

.weekly-calendar {
  display: grid;
  gap: 4px;
}

.weekly-row {
  width: 100%;
  border: 0;
  background: transparent;
  border-radius: 9px;
  min-height: 38px;
  align-items: center;
  padding: 4px 0;
  font: inherit;
  font-size: 12px;
  color: var(--text);
  cursor: pointer;
}

.weekly-row:hover:not(:disabled):not(.selected) {
  background: var(--lavender);
}

.weekly-row.selected {
  background: var(--lavender);
  color: var(--primary-dark);
  font-weight: 700;
  box-shadow: inset 0 0 0 2px var(--primary);
}

.weekly-row:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* Intake history scope note */

.history-scope-note {
  margin: 0 0 12px;
  font-size: 12px;
  color: var(--muted);
}

.med-select select {
  width: 100%;
  height: 44px;
  padding: 0 12px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: white;
  color: var(--text);
  font-size: 13px;
  font-weight: 500;
  font-family: inherit;
  outline: none;
  cursor: pointer;
  appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='%23756b85' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 14px center;
}

.med-select select:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(139, 92, 199, 0.12);
}

/* ---------- Adherence donut ---------- */

.adherence-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 18px;
  margin-bottom: 14px;
  border: 1px solid var(--border);
  border-radius: 20px;
  background: white;
}

.donut {
  width: 140px;
  height: 140px;
}

.donut svg {
  width: 100%;
  height: 100%;
}

.donut-ring {
  transition: stroke-dashoffset 0.6s ease;
}

.donut-number {
  font-family: inherit;
  font-size: 25px;
  font-weight: 700;
  fill: var(--text);
}

.donut-label {
  font-family: inherit;
  font-size: 11px;
  fill: var(--muted);
}

.adherence-note {
  margin: 10px 0 0;
  font-size: 13px;
  text-align: center;
  color: var(--muted);
}

.adherence-note strong {
  color: var(--primary-dark);
}

/* ---------- Summary cards ---------- */

.summary-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  margin-bottom: 14px;
}

.summary-card {
  padding: 14px 8px;
  border-radius: 16px;
  text-align: center;
  border: 1px solid var(--border);
}

.summary-card.taken {
  background: #e5f6e9;
  border-color: #c4e8ce;
}

.summary-card.missed {
  background: #fdeaea;
  border-color: #f3cccc;
}

.summary-card.total {
  background: var(--lavender);
  border-color: #d9c7f0;
}

.summary-number {
  display: block;
  font-size: 24px;
  font-weight: 700;
  line-height: 1;
}

.summary-card.taken .summary-number {
  color: #258647;
}

.summary-card.missed .summary-number {
  color: #c0392b;
}

.summary-card.total .summary-number {
  color: var(--primary-dark);
}

.summary-label {
  display: block;
  margin-top: 6px;
  font-size: 11px;
  font-weight: 600;
  color: var(--muted);
}

/* ---------- Bar chart ---------- */

.chart-card {
  padding: 18px;
  margin-bottom: 20px;
  border: 1px solid var(--border);
  border-radius: 20px;
  background: white;
}

.chart-card h2 {
  margin: 0 0 14px;
  font-size: 15px;
  font-weight: 600;
  color: var(--text);
}

.chart-body {
  display: flex;
  gap: 6px;
}

.y-axis {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  align-items: flex-end;
  height: 150px;
  flex-shrink: 0;
  padding-bottom: 22px; /* align ticks with the plot area above labels */
}

.y-tick {
  font-size: 10px;
  font-weight: 600;
  color: var(--muted);
  line-height: 1;
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  height: 150px;
  flex: 1;
  min-width: 0;
}

.bar-group {
  flex: 1;
  min-width: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.bar-pair {
  flex: 1;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  gap: 4px;
}

.bar-col {
  height: 100%;
  width: 16px;
  min-width: 0;
  flex-shrink: 1;
  display: flex;
  align-items: flex-end;
}

.bar {
  width: 100%;
  min-height: 3px;
  border-radius: 6px 6px 2px 2px;
  position: relative;
  transition: height 0.4s ease;
}

.taken-bar {
  background: var(--primary);
}

.missed-bar {
  background: #e2a1a1;
}

.bar-value {
  position: absolute;
  top: -16px;
  left: 50%;
  transform: translateX(-50%);
  font-size: 10px;
  font-weight: 700;
  color: var(--muted);
}

.bar-label {
  margin: 8px 0 0;
  text-align: center;
  font-size: 10px;
  font-weight: 600;
  color: var(--muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.bar-label.hidden {
  visibility: hidden;
}

.chart-legend {
  display: flex;
  justify-content: center;
  gap: 18px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--lavender);
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--muted);
}

.legend-dot {
  width: 11px;
  height: 11px;
  border-radius: 3px;
}

.taken-dot {
  background: var(--primary);
}

.missed-dot {
  background: #e2a1a1;
}

/* ---------- Intake history ---------- */

.section-head {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 10px;
  margin-bottom: 14px;
}

.section-head h2 {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  color: var(--text);
}

.history-tabs {
  display: flex;
  gap: 6px;
}

.history-tab {
  flex: 1;
  min-height: 40px;
  padding: 8px;
  border: 1.5px solid var(--border);
  border-radius: 10px;
  background: white;
  color: var(--muted);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: 0.15s ease;
}

.history-tab.active {
  border-color: var(--primary);
  background: var(--lavender);
  color: var(--primary-dark);
  font-weight: 600;
}

.date-group {
  margin-bottom: 16px;
}

.date-heading {
  margin: 0 0 8px;
  font-size: 13px;
  font-weight: 600;
  color: var(--primary-dark);
}

.history-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 13px;
  margin-bottom: 8px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: white;
}

.history-icon {
  width: 50px;
  height: 50px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
}

.history-icon svg {
  width: 20px;
  height: 20px;
}

.history-icon.taken {
  background: #e5f6e9;
  color: #258647;
}

.history-icon.missed {
  background: #fdeaea;
  color: #c0392b;
}

.history-details {
  flex: 1;
  min-width: 0;
}

.history-details h4 {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
}

.history-details p {
  margin: 2px 0 0;
  font-size: 11px;
  color: var(--muted);
}

.status-badge {
  flex-shrink: 0;
  padding: 7px 10px;
  border-radius: 8px;
  font-size: 10px;
  font-weight: 700;
}

.badge-taken {
  background: #e5f6e9;
  color: #258647;
}

.badge-missed {
  background: #fdeaea;
  color: #c0392b;
}

.empty-note {
  padding: 18px;
  border: 1px dashed var(--border);
  border-radius: 16px;
  text-align: center;
  font-size: 13px;
  color: var(--muted);
}

/* ---------- Accessibility ---------- */

.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

button:focus-visible,
select:focus-visible {
  outline: 3px solid var(--primary-dark);
  outline-offset: 3px;
}

@media (prefers-reduced-motion: reduce) {
  * {
    transition: none !important;
  }
}

.history-icon.taken_late,
.badge-taken_late {
  background: #ffedd5;
  color: #c2410c;
}
.status-badge {
  border-radius: 999px;
}
.donut-label {
  font-size: 8px;
}
.summary-row {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.summary-card.late {
  background: #ffedd5;
  border-color: #fed7aa;
}
.summary-card.late .summary-number {
  color: #c2410c;
}
.history-name {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}
.history-name h4 {
  margin: 0;
  overflow-wrap: anywhere;
}
.badge-missed {
  background: #ede9fe;
  color: #6d28d9;
}
.chart-scroll {
  flex: 1;
  min-width: 0;
  overflow-x: auto;
  overflow-y: hidden;
  padding-top: 18px;
}
.y-axis {
  margin-top: 18px;
  box-sizing: border-box;
}
.bar-chart {
  width: 100%;
}
.bar {
  min-height: 0;
}
.history-tabs {
  flex-wrap: wrap;
}
.history-tab {
  white-space: nowrap;
  padding: 8px 4px;
}

.history-tabs,
.period-type-tabs {
  flex-wrap: nowrap;
  overflow-x: auto;
  padding: 4px;
  min-width: 0;
  scrollbar-width: thin;
}
.history-tab,
.period-type-tab {
  flex: 1 0 auto;
  border-radius: 999px;
  white-space: nowrap;
  padding: 8px 14px;
}
.stacked-bar {
  display: flex;
  flex-direction: column;
}
.late-segment {
  background: #e9ad61;
  border-radius: 6px 6px 0 0;
}
.taken-segment {
  background: var(--primary);
  border-radius: 0 0 2px 2px;
}
.stacked-bar > .single-segment {
  border-radius: 6px 6px 2px 2px;
}
.stacked-bar > div {
  flex-shrink: 0;
}
.late-dot {
  background: #e9ad61;
}
.chart-legend {
  flex-wrap: wrap;
  gap: 8px 12px;
}
</style>
