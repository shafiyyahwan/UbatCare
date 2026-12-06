<script setup>
import { computed, ref, watch, onMounted, onUnmounted } from "vue";
import { useRouter } from "vue-router";
import { useMedication } from "../../composables/useMedication";
import { onAuthStateChanged } from "firebase/auth";
import { doc, getDoc } from "firebase/firestore";
import elderlyWoman from "../../assets/elderly-woman.png";
import { auth, db } from "../../firebase";

const router = useRouter();

const user = ref({
  name: "",
});

const unsubscribe = onAuthStateChanged(auth, async (currentUser) => {
  if (!currentUser) {
    router.push("/login");
    return;
  }

  try {
    const snapshot = await getDoc(
      doc(db, "users", currentUser.uid)
    );

    if (snapshot.exists()) {
      user.value.name = snapshot.data().name || "User";
    }
  } catch (err) {
    console.error("Failed to load profile:", err);
  }
});

onUnmounted(() => unsubscribe());

/* ---------- Date and greeting ---------- */

const now = ref(new Date());
let timer;

onMounted(() => {
  timer = setInterval(() => {
    now.value = new Date();
  }, 1000);
});

onUnmounted(() => clearInterval(timer));

const greeting = computed(() => {
  const hour = now.value.getHours();

  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
});

const currentDate = computed(() =>
  now.value.toLocaleDateString("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  }),
);

/* ---------- Medication data ---------- */

// One medicine object may carry several scheduled times.
const { meds, intake } = useMedication();

// Intake records are stored separately, keyed "medId|time", so
// editing or deleting medicines keeps previous intake history.

function intakeKey(medId, time) {
  return `${medId}|${time}`;
}

const TIME_PATTERN = /^([01]\d|2[0-3]):[0-5]\d$/;

/* ---------- Medication progress ---------- */

// Flat dose list derived from medicines + intake records.
// Drafts and medicines with reminders turned off are skipped, and
// invalid or empty times are ignored so one bad record cannot break Home.
const doses = computed(() =>
  meds.value
    .filter((med) => med.status !== "draft" && med.remindersEnabled !== false)
    .flatMap((med) =>
      (med.times || [])
        .filter((time) => typeof time === "string" && TIME_PATTERN.test(time))
        .map((time) => {
          const hour = Number(time.split(":")[0]);
          const record = intake[intakeKey(med.id, time)] || {};

          return {
            id: med.id,
            key: intakeKey(med.id, time),
            name: med.name,
            // Scanned medicines show the instruction exactly as printed on the label.
            purpose: med.purpose || med.dosage_instruction || "",
            dosage:
              [med.strength, med.quantity].filter(Boolean).join(" · ") || "—",
            time,
            period: hour < 12 ? "Morning" : hour < 18 ? "Afternoon" : "Night",
            taken: !!record.taken,
            takenAt: record.takenAt || null,
          };
        }),
    ),
);

const totalCount = computed(() => doses.value.length);

const takenCount = computed(
  () => doses.value.filter((med) => med.taken).length,
);

const remainingCount = computed(() => totalCount.value - takenCount.value);

const progressPercent = computed(() =>
  totalCount.value
    ? Math.round((takenCount.value / totalCount.value) * 100)
    : 0,
);

const circumference = 2 * Math.PI * 50;

const dashOffset = computed(
  () => circumference * (1 - progressPercent.value / 100),
);

const pendingDoses = computed(() =>
  doses.value
    .filter((med) => !med.taken)
    .sort((a, b) => a.time.localeCompare(b.time)),
);
function minutesUntil(time) {
  const [h, m] = time.split(":").map(Number);
  return h * 60 + m - now.value.getHours() * 60 - now.value.getMinutes();
}
const reminderSlots = computed(() =>
  [...new Set(pendingDoses.value.map((m) => m.time))]
    .filter((time) => minutesUntil(time) <= 15)
    .map((time) => ({
      time,
      minutes: minutesUntil(time),
      doses: pendingDoses.value.filter((m) => m.time === time),
    })),
);
const duePopup = ref(null);
const notified = new Set();
let audioContext;
async function enableSound() {
  try {
    const Audio = window.AudioContext || window.webkitAudioContext;
    if (!Audio) return;
    audioContext ||= new Audio();
    await audioContext.resume();
    soundEnabled.value = audioContext.state === "running";
  } catch {
    soundEnabled.value = false;
  }
}
const soundEnabled = ref(false);
function playReminder() {
  if (!audioContext || audioContext.state !== "running") return;
  const tone = audioContext.createOscillator();
  const volume = audioContext.createGain();
  tone.frequency.value = 660;
  volume.gain.value = 0.08;
  tone.connect(volume).connect(audioContext.destination);
  tone.start();
  tone.stop(audioContext.currentTime + 0.35);
}
watch(
  reminderSlots,
  (slots) => {
    const due = slots.filter(
      (slot) => slot.minutes === 0 && !notified.has(slot.time),
    );
    if (!due.length) return;
    due.forEach((slot) => notified.add(slot.time));
    duePopup.value = due[0].time;
    playReminder();
  },
  { immediate: true },
);
onUnmounted(() => {
  audioContext?.close();
});
function timeSlots(doses) {
  return [...new Set(doses.map((m) => m.time))].map((time) => ({
    time,
    doses: doses.filter((m) => m.time === time),
  }));
}
const timeline = computed(() =>
  ["Morning", "Afternoon", "Night"]
    .map((period) => ({
      period,
      doses: doses.value
        .filter((med) => med.period === period)
        .sort((a, b) => a.time.localeCompare(b.time)),
    }))
    .filter((group) => group.doses.length),
);
const expanded = ref(["Morning", "Afternoon", "Night"]);
function toggleGroup(period) {
  expanded.value = expanded.value.includes(period)
    ? expanded.value.filter((item) => item !== period)
    : [...expanded.value, period];
}
function groupState(group) {
  return group.doses.every((m) => m.taken)
    ? "checked"
    : group.doses.some((m) => m.taken)
      ? "mixed"
      : "empty";
}
function toggleDose(med) {
  if (med.taken) {
    if (window.confirm("Remove this intake record?")) {
      delete intake[med.key];
    }
  } else if (
    isDue(med.time) &&
    window.confirm("Confirm this dose has already been taken?")
  )
    markTaken(med.key);
}
function toggleAll(group) {
  if (groupState(group) === "checked") return;
  const due = group.doses.filter((m) => !m.taken && isDue(m.time));
  if (
    due.length &&
    window.confirm(
      "Confirm all " +
        due.length +
        " due, unrecorded doses in this group have actually been taken?",
    )
  ) {
    due.forEach((m) => markTaken(m.key));
  }
}
function isDue(time) {
  const [h, m] = time.split(":").map(Number);
  return now.value.getHours() * 60 + now.value.getMinutes() >= h * 60 + m;
}
function doseStatus(med) {
  return med.taken ? "Taken" : isDue(med.time) ? "Not recorded" : "Upcoming";
}

/* ---------- Helpers ---------- */

function formatTime(time) {
  const [hour, minute] = time.split(":").map(Number);
  const period = hour >= 12 ? "PM" : "AM";

  return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${period}`;
}

function markTaken(key) {
  if (!intake[key] && isDue(key.split("|")[1])) {
    intake[key] = { taken: true, takenAt: new Date().toISOString() };
  }
}

</script>

<template>
  <div class="dashboard">
    <!-- Scrollable content -->
    <main class="dash-scroll">
        <!-- Header -->
        <header class="header">
          <div>
            <p class="date">{{ currentDate }}</p>
            <h1>{{ greeting }},</h1>
            <h1 class="user-name">{{ user.name }}!</h1>
          </div>

          <button
            class="avatar"
            aria-label="View profile"
            @click="router.push('/elderly/profile')"
          >
            {{ user.name.charAt(0) }}
          </button>
        </header>

        <!-- Illustrated reminder banner -->
        <section class="reminder-banner">
          <div class="reminder-text">
            <h2>Don't forget to take your medication!</h2>
            <p>Stay on schedule for better health.</p>
          </div>

          <img
            :src="elderlyWoman"
            alt="Elderly woman holding medication and water"
            class="reminder-image"
          />
        </section>

        <!-- Today's progress -->
        <section class="progress-card">
          <h2>Today's Progress</h2>

          <div class="progress-content">
            <div class="progress-chart">
              <svg viewBox="0 0 120 120">
                <!-- Background ring -->
                <circle
                  cx="60"
                  cy="60"
                  r="50"
                  fill="none"
                  stroke="#e8ddf8"
                  stroke-width="11"
                />

                <!-- Dynamic progress ring -->
                <circle
                  v-if="takenCount > 0"
                  class="progress-ring"
                  cx="60"
                  cy="60"
                  r="50"
                  fill="none"
                  stroke="#8b5cc7"
                  stroke-width="11"
                  stroke-linecap="round"
                  :stroke-dasharray="circumference"
                  :stroke-dashoffset="dashOffset"
                  transform="rotate(-90 60 60)"
                />

                <text x="60" y="58" text-anchor="middle" class="chart-number">
                  {{ takenCount }}/{{ totalCount }}
                </text>

                <text x="60" y="76" text-anchor="middle" class="chart-label">
                  Taken
                </text>
              </svg>
            </div>

            <div class="progress-info">
              <div class="progress-stat">
                <span class="stat-dot taken-dot"></span>
                <div>
                  <strong>{{ takenCount }}</strong>
                  <p>Taken</p>
                </div>
              </div>

              <div class="progress-stat">
                <span class="stat-dot remaining-dot"></span>
                <div>
                  <strong>{{ remainingCount }}</strong>
                  <p>Remaining</p>
                </div>
              </div>
            </div>
          </div>

          <p class="progress-message">
            {{ progressPercent }}% of today's schedule completed
          </p>
        </section>

        <!-- Visible only near or after scheduled time -->
        <section
          v-for="slot in reminderSlots"
          :key="slot.time"
          class="compact-reminder"
        >
          <div class="reminder-heading">
            <svg
              width="22"
              height="22"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
            >
              <path
                d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"
              />
            </svg>
            Medication Reminder
          </div>
          <div class="reminder-inner" aria-live="polite">
            <p>
              {{
                slot.minutes > 0
                  ? `Due in ${slot.minutes} minute${slot.minutes === 1 ? "" : "s"}`
                  : slot.minutes === 0
                    ? "It's medication time!"
                    : "Intake not recorded"
              }}
            </p>
            <strong>{{ formatTime(slot.time) }}</strong>
            <p>
              {{ slot.doses.length }} unrecorded scheduled
              {{ slot.doses.length === 1 ? "dose" : "doses" }}
            </p>
            <p>{{ slot.doses.map((m) => m.name).join(", ") }}</p>
          </div>
        </section>
        <section class="schedule">
          <div class="section-head">
            <h2>Today's Schedule</h2>
            <button class="see-all" @click="router.push('/elderly/medicine')">
              View all
            </button>
          </div>

          <p v-if="!timeline.length" class="empty-schedule">
            No medicines scheduled yet. Go to Medicines to add one.
          </p>

          <div class="period-list">
            <article
              v-for="group in timeline"
              :key="group.period"
              class="period-card"
              :class="group.period.toLowerCase()"
            >
              <div class="period-header">
                <button
                  class="period-toggle"
                  :aria-expanded="expanded.includes(group.period)"
                  @click="toggleGroup(group.period)"
                >
                  <svg
                    width="26"
                    height="26"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="1.8"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  >
                    <template v-if="group.period === 'Morning'">
                      <path
                        d="M12 2v2m-7 1 1.5 1.5M2 12h2m15-7-1.5 1.5M12 6a6 6 0 0 1 6 6M6 12a6 6 0 0 1 6-6"
                      />
                      <path
                        d="M7 21a4 4 0 1 1 1-7.9A6 6 0 0 1 19 14a3.5 3.5 0 0 1 0 7Z"
                      />
                    </template>
                    <template v-else-if="group.period === 'Afternoon'">
                      <circle cx="12" cy="12" r="4" />
                      <path
                        d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2"
                      />
                    </template>
                    <template v-else>
                      <path
                        d="M20.9 13.3A9 9 0 0 1 10.7 3.1 9 9 0 1 0 20.9 13.3Z M18 2v6m-3-3h6"
                      />
                    </template>
                  </svg>
                  <span>{{ group.period }}</span
                  ><svg
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    :class="{ rotated: expanded.includes(group.period) }"
                  >
                    <path d="m6 9 6 6 6-6" />
                  </svg>
                </button>
                <button
                  class="check-target"
                  role="checkbox"
                  :aria-checked="
                    groupState(group) === 'mixed'
                      ? 'mixed'
                      : groupState(group) === 'checked'
                  "
                  :aria-label="'Record due doses for ' + group.period"
                  :disabled="
                    groupState(group) === 'checked' ||
                    !group.doses.some((m) => !m.taken && isDue(m.time))
                  "
                  @click="toggleAll(group)"
                >
                  <span class="dose-check" :class="groupState(group)"
                    ><svg
                      v-if="groupState(group) !== 'empty'"
                      width="18"
                      height="18"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      stroke-width="3"
                      stroke-linecap="round"
                      stroke-linejoin="round"
                    >
                      <path
                        :d="
                          groupState(group) === 'checked'
                            ? 'm5 12 4 4L19 6'
                            : 'M6 12h12'
                        "
                      /></svg
                  ></span>
                </button>
              </div>
              <div v-if="expanded.includes(group.period)" class="period-doses">
                <div
                  v-for="slot in timeSlots(group.doses)"
                  :key="slot.time"
                  class="period-dose"
                >
                  <p class="dose-time">{{ formatTime(slot.time) }}</p>
                  <div v-for="med in slot.doses" :key="med.key" class="dose-row">
                    <svg
                      class="dose-pill"
                      width="28"
                      height="28"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      stroke-width="1.8"
                      stroke-linecap="round"
                    >
                      <path
                        d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z M8.5 8.5l7 7"
                      />
                    </svg>
                    <div class="med-details">
                      <h3>{{ med.name }}</h3>
                      <p v-if="med.purpose">{{ med.purpose }}</p>
                      <p>{{ med.dosage }}</p>
                    </div>
                    <button
                      class="check-target"
                      role="checkbox"
                      :aria-checked="med.taken"
                      :aria-label="
                        med.name +
                        ' at ' +
                        formatTime(med.time) +
                        ': ' +
                        doseStatus(med)
                      "
                      :disabled="!med.taken && !isDue(med.time)"
                      @click="toggleDose(med)"
                    >
                      <span class="dose-check" :class="{ checked: med.taken }"
                        ><svg
                          v-if="med.taken"
                          width="18"
                          height="18"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          stroke-width="3"
                          stroke-linecap="round"
                          stroke-linejoin="round"
                        >
                          <path d="m5 12 4 4L19 6" /></svg
                      ></span>
                    </button>
                  </div>
                </div>
              </div>
            </article>
          </div>
        </section>
    </main>

    <div
      v-if="duePopup"
      class="reminder-overlay"
      role="alertdialog"
      aria-label="Medication reminder"
    >
      <div class="reminder-dialog">
        <h2>It's medication time!</h2>
        <p>{{ formatTime(duePopup) }} — check your prescribed schedule.</p>
        <button
          @click="
            duePopup = null;
          "
        >
          View schedule
        </button>
      </div>
    </div>

  </div>
</template>

<style scoped>
/* ---------- Layout ---------- */

.dashboard {
  position: relative;
  height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--background);
}

.dash-scroll {
  flex: 1;
  min-height: 0;
  padding: 16px;
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-width: none;
  overscroll-behavior: contain;
}

.dash-scroll::-webkit-scrollbar {
  display: none;
}

/* ---------- Header ---------- */

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18px;
}

.date {
  margin: 0 0 7px;
  font-size: 11px;
  color: var(--muted);
}

.header h1 {
  margin: 0;
  font-size: 22px;
  line-height: 1.35;
  font-weight: 600;
  color: var(--text);
}

.header .user-name {
  font-size: 25px;
  font-weight: 700;
  color: var(--primary-dark);
}

.avatar {
  width: 46px;
  height: 46px;
  flex-shrink: 0;
  border: none;
  border-radius: 50%;
  background: var(--lavender);
  color: var(--primary-dark);
  font-size: 20px;
  font-weight: 600;
  cursor: pointer;
}

/* ---------- Reminder banner ---------- */

.reminder-banner {
  position: relative;
  display: flex;
  align-items: center;
  min-height: 125px;
  padding: 18px;
  margin-bottom: 18px;
  overflow: hidden;
  border-radius: 20px;
  background: #e8ddf8;
}

.reminder-text {
  position: relative;
  width: 55%;
  z-index: 1;
}

.reminder-text h2 {
  margin: 0 0 8px;
  font-size: 16px;
  line-height: 1.5;
  font-weight: 700;
  color: var(--primary-dark);
}

.reminder-text p {
  margin: 0;
  font-size: 11px;
  line-height: 1.6;
  color: #75628e;
}

.reminder-image {
  position: absolute;
  right: -8px;
  bottom: -10px;
  width: 55%;
  height: 115%;
  object-fit: contain;
  object-position: right bottom;
}

/* ---------- Today's progress ---------- */

.progress-card {
  padding: 18px;
  margin-bottom: 20px;
  border: 1px solid var(--border);
  border-radius: 20px;
  background: white;
}

.progress-card h2 {
  margin: 0 0 16px;
  font-size: 17px;
  font-weight: 600;
  color: var(--text);
}

.progress-content {
  display: flex;
  align-items: center;
  justify-content: space-around;
  gap: 16px;
}

.progress-chart {
  width: 125px;
  height: 125px;
  flex-shrink: 0;
}

.progress-chart svg {
  width: 100%;
  height: 100%;
}

.progress-ring {
  transition: stroke-dashoffset 0.6s ease;
}

.chart-number {
  font-family: inherit;
  font-size: 25px;
  font-weight: 700;
  fill: var(--text);
}

.chart-label {
  font-family: inherit;
  font-size: 11px;
  fill: var(--muted);
}

.progress-info {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.progress-stat {
  display: flex;
  align-items: center;
  gap: 10px;
}

.stat-dot {
  width: 11px;
  height: 11px;
  flex-shrink: 0;
  border-radius: 50%;
}

.taken-dot {
  background: var(--primary);
}

.remaining-dot {
  background: var(--lavender);
}

.progress-stat strong {
  font-size: 20px;
  line-height: 1;
  color: var(--text);
}

.progress-stat p {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--muted);
}

.progress-message {
  margin: 16px 0 0;
  padding-top: 12px;
  border-top: 1px solid var(--lavender);
  text-align: center;
  font-size: 11px;
  color: var(--muted);
}

/* ---------- Medication schedule ---------- */

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 12px;
}

.section-head h2 {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  color: var(--text);
}

.see-all {
  padding: 8px 0;
  border: none;
  background: transparent;
  color: var(--primary-dark);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}

.empty-schedule {
  margin: 20px 0;
  text-align: center;
  font-size: 13px;
  line-height: 1.6;
  color: var(--muted);
}

.med-details {
  flex: 1;
  min-width: 0;
}

.med-details h3 {
  margin: 0;
  overflow-wrap: anywhere;
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
}

.med-details p {
  margin: 3px 0 0;
  font-size: 12px;
  color: var(--muted);
}

/* ---------- Accessibility ---------- */

button:focus-visible {
  outline: 3px solid var(--primary-dark);
  outline-offset: 3px;
}

@media (prefers-reduced-motion: reduce) {
  * {
    transition: none !important;
  }
}

/* Compact reminder and pastel schedule */
.compact-reminder {
  padding: 12px;
  margin-bottom: 16px;
  border-radius: 18px;
  background: #8b5cc7;
  color: white;
}
.reminder-heading {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 8px;
}
.reminder-inner {
  background: white;
  color: var(--text);
  border-radius: 12px;
  padding: 12px;
}
.reminder-inner p {
  margin: 3px 0;
  font-size: 13px;
  color: var(--muted);
}
.reminder-inner strong {
  font-size: 22px;
}
.reminder-overlay {
  position: fixed;
  inset: 0;
  z-index: 100;
  background: #0006;
  display: grid;
  place-items: center;
  padding: 20px;
}
.reminder-dialog {
  background: white;
  border-radius: 20px;
  padding: 20px;
  width: min(340px, 100%);
  box-sizing: border-box;
  color: var(--text);
}
.reminder-dialog h2 {
  margin: 0;
  font-size: 20px;
}
.reminder-dialog button,
.sound-setting {
  border: 0;
  border-radius: 12px;
  padding: 12px;
  background: #8053b6;
  color: white;
  font: inherit;
  cursor: pointer;
}
.sound-setting {
  margin-bottom: 16px;
}
.period-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.period-card {
  border-radius: 16px;
  padding: 16px;
  background: var(--period-bg);
  color: var(--period-ink);
}
.period-card.morning {
  --period-bg: #fff0bd;
  --period-ink: #98600e;
}
.period-card.afternoon {
  --period-bg: #dfebff;
  --period-ink: #285fa8;
}
.period-card.night {
  --period-bg: #ead9fc;
  --period-ink: #7840ad;
}
.period-header,
.dose-row {
  display: flex;
  align-items: center;
  gap: 10px;
}
.period-toggle {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 4px 8px;
  background: none;
  border: 0;
  color: inherit;
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}
.period-toggle svg {
  flex-shrink: 0;
}
.period-toggle .rotated {
  transform: rotate(180deg);
}
.period-doses {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.period-dose {
  background: white;
  border-radius: 12px;
  padding: 16px;
}
.period-dose .dose-row + .dose-row {
  border-top: 1px solid #eee8f3;
  margin-top: 12px;
  padding-top: 12px;
}
.dose-time {
  margin: 0 0 8px;
  font-size: 12px;
  font-weight: 600;
  color: var(--muted);
}
.dose-pill {
  flex-shrink: 0;
}
.check-target {
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  background: transparent;
  border: 0;
  color: inherit;
  cursor: pointer;
}
.dose-check {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border: 2px solid #a3a3a3;
  border-radius: 6px;
  box-sizing: border-box;
}
.period-header .dose-check {
  border-color: currentColor;
}
.dose-check.checked {
  background: #258647;
  border-color: #258647;
  color: white;
}
.dose-check.mixed {
  border-color: currentColor;
}
.check-target:disabled {
  cursor: default;
}
.check-target:disabled .dose-check:not(.checked) {
  opacity: 0.45;
}
</style>