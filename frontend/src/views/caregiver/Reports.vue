<script setup>
import { computed, ref } from "vue";
import { useFamily } from "../../composables/useFamily";
import FamilySelector from "../../components/FamilySelector.vue";

const { selectedPatient, doseLogs } = useFamily();

/* Timezone-safe local date formatter. */
function localDate(d = new Date()) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

const TODAY = localDate();

/* Dummy dose records — connect to Firebase dose_logs when ready. */
const doseRecords = ref([
  { id: "r1", med: "Metformin", dosage: "500 mg · 1 tablet", time: "08:00", date: TODAY, status: "taken" },
  { id: "r2", med: "Vitamin D", dosage: "1 capsule", time: "08:00", date: TODAY, status: "taken" },
  { id: "r3", med: "Metformin", dosage: "500 mg · 1 tablet", time: "20:00", date: TODAY, status: "upcoming" },
  { id: "r4", med: "Atorvastatin", dosage: "10 mg · 1 tablet", time: "21:00", date: TODAY, status: "upcoming" },
  { id: "r5", med: "Metformin", dosage: "500 mg · 1 tablet", time: "08:00", date: "2026-12-05", status: "taken" },
  { id: "r6", med: "Vitamin D", dosage: "1 capsule", time: "08:00", date: "2026-12-05", status: "missed" },
  { id: "r7", med: "Atorvastatin", dosage: "10 mg · 1 tablet", time: "21:00", date: "2026-12-05", status: "taken" },
  { id: "r8", med: "Metformin", dosage: "500 mg · 1 tablet", time: "08:00", date: "2026-12-04", status: "missed" },
  { id: "r9", med: "Vitamin D", dosage: "1 capsule", time: "08:00", date: "2026-12-04", status: "taken" },
]);

/* ---------- Overview: calendar period filter ---------- */

const periodType = ref("daily"); // 'daily' | 'weekly' | 'monthly'
const periodAnchor = ref(TODAY);

const periodTypeOptions = [
  { value: "daily", label: "Daily" },
  { value: "weekly", label: "Weekly" },
  { value: "monthly", label: "Monthly" },
];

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
    end.setDate(end.getDate() + 6);
    return { start: iso(start), end: iso(end) };
  }

  return {
    start: iso(new Date(anchor.getFullYear(), anchor.getMonth(), 1)),
    end: iso(new Date(anchor.getFullYear(), anchor.getMonth() + 1, 0)),
  };
});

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
    const from = fmt(start, { day: "numeric", month: sameMonth ? undefined : "short" });
    const to = fmt(end, { day: "numeric", month: "short" });
    return `${from} – ${to}`;
  }
  return fmt(start, { month: "short", year: "numeric" });
});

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

const selectedMed = ref("all");
const historyFilter = ref("all"); // 'all' | 'taken' | 'missed'

const medicationOptions = computed(() => [
  { value: "all", label: "All Medications" },
  ...[...new Set(doseRecords.value.map((r) => r.med))].map((med) => ({
    value: med,
    label: med,
  })),
]);

const overviewRecords = computed(() => {
  const { start, end } = overviewRange.value;

  return doseRecords.value.filter(
    (r) =>
      r.date >= start &&
      r.date <= end &&
      (selectedMed.value === "all" || r.med === selectedMed.value),
  );
});

const scoredRecords = computed(() =>
  overviewRecords.value.filter((r) => r.status !== "upcoming"),
);

/* ---------- Summary statistics ---------- */

const takenCount = computed(
  () => scoredRecords.value.filter((r) => r.status === "taken").length,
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

const barGranularity = computed(() => {
  if (periodType.value === "daily") return "time";
  if (periodType.value === "weekly") return "day";
  return "week";
});

function weekStart(date) {
  const d = new Date(date + "T00:00:00");
  const day = (d.getDay() + 6) % 7;
  d.setDate(d.getDate() - day);
  return localDate(d);
}

const barChart = computed(() => {
  const { start, end } = overviewRange.value;
  const granularity = barGranularity.value;
  const groups = new Map();

  for (const record of scoredRecords.value) {
    const key =
      granularity === "time"
        ? record.time
        : granularity === "day"
          ? record.date
          : weekStart(record.date);

    if (!groups.has(key)) {
      groups.set(key, { key, taken: 0, missed: 0 });
    }
    groups.get(key)[record.status]++;
  }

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
      entries.push(groups.get(key) || { key, taken: 0, missed: 0 });
      cursor.setDate(cursor.getDate() + 1);
    }
  } else {
    const cursor = new Date(weekStart(start) + "T00:00:00");
    const last = new Date(end + "T00:00:00");
    while (cursor <= last) {
      const key = iso(cursor);
      entries.push(groups.get(key) || { key, taken: 0, missed: 0 });
      cursor.setDate(cursor.getDate() + 7);
    }
  }

  const peak = Math.max(1, ...entries.map((g) => Math.max(g.taken, g.missed)));
  const yStep = Math.max(1, Math.ceil(peak / 4));
  const yMax = yStep * Math.ceil(peak / yStep);

  return {
    entries: entries.map((group) => ({
      ...group,
      label: barLabel(group.key),
      takenHeight: Math.round((group.taken / yMax) * 100),
      missedHeight: Math.round((group.missed / yMax) * 100),
    })),
    yMax,
    yStep,
  };
});

const labelEvery = computed(() => {
  const count = barChart.value.entries.length;
  if (count <= 8) return 1;
  if (count <= 14) return 2;
  return 3;
});

const yTicks = computed(() => {
  const { yMax, yStep } = barChart.value;
  const ticks = [];
  for (let value = yMax; value > 0; value -= yStep) ticks.push(value);
  ticks.push(0);
  return ticks;
});

function barLabel(key) {
  const granularity = barGranularity.value;

  if (granularity === "time") {
    const [hour] = key.split(":").map(Number);
    return `${hour % 12 || 12}${hour >= 12 ? "PM" : "AM"}`;
  }
  if (granularity === "day") {
    return new Date(key + "T00:00:00").toLocaleDateString("en-GB", {
      weekday: "short",
    });
  }
  return new Date(key + "T00:00:00").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
  });
}

/* ---------- Intake history grouped by date ---------- */

const intakeRecords = computed(() => overviewRecords.value);

const groupedHistory = computed(() => {
  let records = intakeRecords.value.filter((r) => r.status !== "upcoming");

  if (historyFilter.value !== "all") {
    records = records.filter((r) =>
      historyFilter.value === "taken"
        ? r.status === "taken"
        : r.status === "missed",
    );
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

function formatTime(time) {
  const [hour, minute] = String(time).split(":").map(Number);
  return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${
    hour >= 12 ? "PM" : "AM"
  }`;
}
</script>

<template>
  <section class="tab-page">
    <h1>Reports</h1>
    <p class="page-description">
      See how well your family member's medication schedule is followed.
    </p>

    <FamilySelector />

    <template v-if="selectedPatient">
      <!-- Period filters -->
      <div class="filter-bar">
        <div class="period-type-tabs">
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

          <span class="period-label">{{ periodLabel }}</span>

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
        </div>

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
                ? `Adherence ${adherencePercent} percent`
                : 'No adherence data'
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
              adherence
            </text>
          </svg>
        </div>
        <p v-if="totalCount" class="adherence-note">
          {{ selectedPatient.name }} took
          <strong>{{ takenCount }}</strong> of
          <strong>{{ totalCount }}</strong> scheduled
          {{ totalCount === 1 ? "dose" : "doses" }}.
        </p>
      </div>

      <!-- Summary cards -->
      <div class="summary-row">
        <div class="summary-card taken">
          <span class="summary-number">{{ takenCount }}</span>
          <span class="summary-label">Taken</span>
        </div>
        <div class="summary-card missed">
          <span class="summary-number">{{ missedCount }}</span>
          <span class="summary-label">Missed</span>
        </div>
        <div class="summary-card total">
          <span class="summary-number">{{ totalCount }}</span>
          <span class="summary-label">Total Doses</span>
        </div>
      </div>

      <!-- Bar chart -->
      <div class="chart-card">
        <h2>
          {{
            { time: "By Time", day: "By Day", week: "By Week" }[
              barGranularity
            ]
          }}
        </h2>

        <div class="chart-body">
          <div class="y-axis" :aria-hidden="true">
            <span v-for="tick in yTicks" :key="tick" class="y-tick">
              {{ tick }}
            </span>
          </div>

          <div class="bar-chart" role="img" aria-label="Taken versus missed doses">
            <div
              v-for="(group, index) in barChart.entries"
              :key="group.key"
              class="bar-group"
            >
              <div class="bar-pair">
                <div class="bar-col">
                  <div
                    class="bar taken-bar"
                    :style="{ height: group.takenHeight + '%' }"
                  >
                    <span v-if="group.taken" class="bar-value">{{ group.taken }}</span>
                  </div>
                </div>
                <div class="bar-col">
                  <div
                    class="bar missed-bar"
                    :style="{ height: group.missedHeight + '%' }"
                  >
                    <span v-if="group.missed" class="bar-value">{{ group.missed }}</span>
                  </div>
                </div>
              </div>
              <p class="bar-label" :class="{ hidden: index % labelEvery !== 0 }">
                {{ group.label }}
              </p>
            </div>
          </div>
        </div>

        <div class="chart-legend">
          <span class="legend-item">
            <span class="legend-dot taken-dot" aria-hidden="true"></span> Taken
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
              v-for="option in ['all', 'taken', 'missed']"
              :key="option"
              type="button"
              role="tab"
              class="history-tab"
              :class="{ active: historyFilter === option }"
              :aria-selected="historyFilter === option"
              @click="historyFilter = option"
            >
              {{ option.charAt(0).toUpperCase() + option.slice(1) }}
            </button>
          </div>
        </div>

        <p class="history-scope-note">
          Showing records for {{ periodLabel }}.
        </p>

        <p v-if="!groupedHistory.length" class="empty-note">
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
                v-if="dose.status === 'taken'"
                width="20"
                height="20"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.5"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path d="m5 12 4 4L19 6" />
              </svg>
              <svg
                v-else
                width="20"
                height="20"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.5"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path d="M6 6l12 12M18 6 6 18" />
              </svg>
            </div>

            <div class="history-details">
              <h4>{{ dose.med }}</h4>
              <p>{{ dose.dosage }}</p>
              <p>Scheduled: {{ formatTime(dose.time) }}</p>
            </div>

            <span
              class="status-badge"
              :class="dose.status === 'taken' ? 'badge-taken' : 'badge-missed'"
            >
              {{ dose.status === "taken" ? "Taken" : "Missed" }}
            </span>
          </article>
        </div>
      </div>
    </template>

    <p v-else class="empty-note">
      Select a family member above to see their reports.
    </p>
  </section>
</template>

<style scoped>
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
}

.nav-arrow:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.period-label {
  flex: 1;
  text-align: center;
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
}

.med-select select {
  width: 100%;
  min-height: 46px;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: white;
  color: var(--text);
  font: inherit;
  font-size: 14px;
}

/* ---------- Adherence donut ---------- */

.adherence-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: white;
  margin-bottom: 14px;
}

.donut {
  width: 130px;
  height: 130px;
  flex-shrink: 0;
}

.donut svg {
  width: 100%;
  height: 100%;
}

.donut-ring {
  transition: stroke-dashoffset 0.6s ease;
}

.donut-number {
  font-size: 24px;
  font-weight: 700;
  fill: var(--text);
}

.donut-label {
  font-size: 11px;
  fill: var(--muted);
}

.adherence-note {
  margin: 0;
  font-size: 13px;
  line-height: 1.6;
  color: var(--muted);
}

.adherence-note strong {
  color: var(--text);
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
  border-radius: 14px;
  text-align: center;
}

.summary-card.taken {
  background: #e5f6e9;
}

.summary-card.missed {
  background: #fbe4e1;
}

.summary-card.total {
  background: var(--lavender);
}

.summary-number {
  display: block;
  font-size: 22px;
  font-weight: 700;
}

.summary-card.taken .summary-number {
  color: #258647;
}

.summary-card.missed .summary-number {
  color: #b3372a;
}

.summary-card.total .summary-number {
  color: var(--primary-dark);
}

.summary-label {
  display: block;
  margin-top: 2px;
  font-size: 11px;
  color: var(--muted);
}

/* ---------- Bar chart ---------- */

.chart-card {
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: white;
  margin-bottom: 14px;
}

.chart-card h2 {
  margin: 0 0 12px;
  font-size: 15px;
  font-weight: 700;
  color: var(--text);
}

.chart-body {
  display: flex;
  gap: 8px;
}

.y-axis {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  height: 160px;
  flex-shrink: 0;
}

.y-tick {
  font-size: 10px;
  color: var(--muted);
  text-align: right;
  min-width: 20px;
}

.bar-chart {
  flex: 1;
  display: flex;
  align-items: flex-end;
  gap: 6px;
  height: 184px;
}

.bar-group {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
  justify-content: flex-end;
}

.bar-pair {
  display: flex;
  align-items: flex-end;
  gap: 3px;
  height: 160px;
  width: 100%;
  justify-content: center;
}

.bar-col {
  width: 14px;
  height: 100%;
  display: flex;
  align-items: flex-end;
}

.bar {
  width: 100%;
  border-radius: 6px 6px 0 0;
  min-height: 2px;
  position: relative;
}

.taken-bar {
  background: var(--primary);
}

.missed-bar {
  background: #e5a4a0;
}

.bar-value {
  position: absolute;
  top: -16px;
  left: 50%;
  transform: translateX(-50%);
  font-size: 10px;
  font-weight: 600;
  color: var(--muted);
}

.bar-label {
  margin: 6px 0 0;
  font-size: 10px;
  color: var(--muted);
  white-space: nowrap;
}

.bar-label.hidden {
  visibility: hidden;
}

.chart-legend {
  display: flex;
  gap: 16px;
  margin-top: 12px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--muted);
}

.legend-dot {
  width: 10px;
  height: 10px;
  border-radius: 3px;
}

.taken-dot {
  background: var(--primary);
}

.missed-dot {
  background: #e5a4a0;
}

/* ---------- Intake history ---------- */

.history-section {
  margin-top: 4px;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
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
  min-height: 36px;
  padding: 6px 12px;
  border: 1.5px solid var(--border);
  border-radius: 999px;
  background: white;
  color: var(--muted);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
}

.history-tab.active {
  border-color: var(--primary);
  background: var(--lavender);
  color: var(--primary-dark);
  font-weight: 600;
}

.history-scope-note {
  margin: 8px 0 0;
  font-size: 12px;
  color: var(--muted);
}

.empty-note {
  margin: 16px 0;
  text-align: center;
  font-size: 13px;
  color: var(--muted);
}

.date-group {
  margin-top: 14px;
}

.date-heading {
  margin: 0 0 8px;
  font-size: 13px;
  font-weight: 600;
  color: var(--muted);
}

.history-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 14px;
  margin-bottom: 8px;
  border: 1px solid var(--border);
  border-radius: 14px;
  background: white;
}

.history-icon {
  width: 38px;
  height: 38px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  border-radius: 11px;
}

.history-icon.taken {
  background: #e5f6e9;
  color: #258647;
}

.history-icon.missed {
  background: #fbe4e1;
  color: #b3372a;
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
  overflow-wrap: anywhere;
}

.history-details p {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--muted);
}

.status-badge {
  flex-shrink: 0;
  padding: 6px 10px;
  border-radius: 8px;
  font-size: 11px;
  font-weight: 600;
}

.badge-taken {
  background: #e5f6e9;
  color: #258647;
}

.badge-missed {
  background: #fbe4e1;
  color: #b3372a;
}

.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

@media (prefers-reduced-motion: reduce) {
  .donut-ring,
  .period-type-tab,
  .nav-arrow {
    transition: none !important;
  }
}
</style>
