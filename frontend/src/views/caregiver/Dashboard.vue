<script setup>
import { computed, ref, watch, onMounted, onUnmounted } from "vue";
import { useRouter } from "vue-router";
import { useFamily } from "../../composables/useFamily";
import { onAuthStateChanged } from "firebase/auth";
import { doc, collection, query, where, onSnapshot } from "firebase/firestore";
import caregiver from "../../assets/caregiver.png";
import { auth, db } from "../../firebase";
import { displayName } from "../../utils/format";
import { isExpired, stockRef, stockStatus, expiryStatus } from "../../utils/medicineStock";
const router = useRouter();
const { familyMembers, selectedPatientId, selectedPatient, selectPatient, meds, loading, error } = useFamily();
const user = ref({name: ""});
const logs = ref([]);
const intakeLoading = ref(false);
const intakeError = ref("");
let stopProfile, stopLogs, generation = 0;
const unsubscribe = onAuthStateChanged(auth, current => {
  stopProfile?.(); user.value = {name: ""};
  if (!current) { stopLogs?.(); ++generation; logs.value = []; return; }
  stopProfile = onSnapshot(doc(db, "users", current.uid), snap => {
    if (auth.currentUser?.uid === current.uid) user.value.name = snap.data()?.name || "Caregiver";
  }, () => { user.value.name = "Caregiver"; });
});
watch(selectedPatientId, id => {
  const version = ++generation;
  stopLogs?.(); logs.value = []; intakeError.value = "";
  intakeLoading.value = !!id;
  if (!id || !auth.currentUser || !familyMembers.value.some(p => p.id === id)) { intakeLoading.value = false; return; }
  const uid = auth.currentUser.uid;
  stopLogs = onSnapshot(query(collection(db, "dose_logs"), where("elderlyId", "==", id)), snap => {
    if (version !== generation || auth.currentUser?.uid !== uid) return;
    logs.value = snap.docs.map(d => d.data()); intakeLoading.value = false;
  }, err => {
    if (version !== generation) return;
    logs.value = []; intakeError.value = err.message; intakeLoading.value = false;
  });
}, { immediate: true, flush: "sync" });
onUnmounted(() => { ++generation; unsubscribe(); stopProfile?.(); stopLogs?.(); });
const ready = computed(() => !!selectedPatient.value && !loading.value && !intakeLoading.value && !error.value && !intakeError.value);
const intake = computed(() => Object.fromEntries(logs.value.filter(l => l.elderlyId === selectedPatientId.value).map(l => [`${l.medicationId}|${l.date}|${l.scheduledTime}`, {...l, taken: ["taken", "taken_late"].includes(l.status)}])));
function intakeKey(id, time) { return `${id}|${today.value}|${time}`; }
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
  const hour = Number(clock.value.hour);

  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
});

const currentDate = computed(() =>
  now.value.toLocaleDateString("en-GB", {
    timeZone: "Asia/Kuala_Lumpur",
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  }),
);

const dateKey = computed(() =>
  new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kuala_Lumpur",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  })
    .formatToParts(now.value)
    .filter((p) => p.type !== "literal")
    .reduce((a, p) => ({ ...a, [p.type]: p.value }), {}),
);
const today = computed(
  () => `${dateKey.value.year}-${dateKey.value.month}-${dateKey.value.day}`,
);
const stockById = ref({});
const stockUid = ref(auth.currentUser?.uid ?? null);
const stopStockAuth = onAuthStateChanged(auth, current => { stockUid.value = current?.uid ?? null; });
onUnmounted(stopStockAuth);
const activeMedicineIds = computed(() => meds.value
  .filter(m => m.elderlyId === selectedPatientId.value && m.active !== false && m.status !== "draft")
  .map(m => String(m.id)).sort());
watch([stockUid, selectedPatientId, () => selectedPatient.value?.status, () => JSON.stringify(activeMedicineIds.value)], ([uid, patientId, connection, ids], _, onCleanup) => {
  stockById.value = {};
  if (!uid || !patientId || connection !== "connected") return;
  let active = true;
  const stops = JSON.parse(ids).map(id => onSnapshot(stockRef(id), snapshot => {
    if (active && auth.currentUser?.uid === uid && selectedPatientId.value === patientId) {
      stockById.value = { ...stockById.value, [id]: snapshot.exists() && snapshot.data().elderlyId === patientId ? snapshot.data() : null };
    }
  }, err => {
    if (active) {
      stockById.value = { ...stockById.value, [id]: null };
      console.error("Unable to load medicine stock", err);
    }
  }));
  onCleanup(() => { active = false; stops.forEach(stop => stop()); });
}, { immediate: true, flush: "sync" });

const medicineAlerts = computed(() => {
  if (!stockUid.value || selectedPatient.value?.status !== "connected" || loading.value || error.value) return [];

  const groups = new Map();

  function add(key, level, title, med, detail = "", note = "") {
    if (!groups.has(key)) groups.set(key, { key, level, title, items: [], note });
    groups.get(key).items.push({ id: med.id, name: med.name || "Medicine", detail });
  }

  for (const med of meds.value) {
    if (med.elderlyId !== selectedPatientId.value || med.active === false || med.status === "draft") continue;

    const expiry = expiryStatus(med.more?.expiry_date, today.value);

    if (expiry?.level === "danger") {
      add("expired", "danger", "Expired medicine", med, "", "Consult your pharmacist for a replacement.");
    } else if (expiry?.level === "warning") {
      if (expiry.label.startsWith("Expires")) {
        add("expiring", "warning", "Expiring soon", med, expiry.label);
      } else {
        add("verify-expiry", "warning", "Check expiry date", med, "", "Verify the expiry date on the label.");
      }
    }

    const stock = stockById.value[String(med.id)];
    const status = stockStatus(stock, med);

    if (!status || status.level === "neutral") continue;

    if (status.label === "Out of stock (recorded)") {
      add("empty", "danger", "Out of stock", med, "", "Please arrange a refill.");
    } else if (status.label === "Low stock (recorded)") {
      add("low", "warning", "Low medicine stock", med, `${stock.remaining} ${stock.unit} left`);
    } else if (status.level === "danger") {
      add("discrepancy", "danger", "Stock discrepancy", med, "", "Please verify the stock count.");
    } else {
      add("verify-stock", "warning", "Check medicine stock", med, "", "Verify the quantity and unit.");
    }
  }

  const order = [
    "expired",
    "empty",
    "discrepancy",
    "low",
    "expiring",
    "verify-expiry",
    "verify-stock"
  ];

  return order.filter(key => groups.has(key)).map(key => {
    const group = groups.get(key);
    if (key === "expired" && group.items.length > 1) group.title = "Expired medicines";
    return group;
  });
});

const clock = computed(() =>
  Object.fromEntries(
    new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Kuala_Lumpur",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    })
      .formatToParts(now.value)
      .map((p) => [p.type, p.value]),
  ),
);

const TIME_PATTERN = /^([01]\d|2[0-3]):[0-5]\d$/;

/* ---------- Medication progress ---------- */

// Flat dose list derived from medicines + intake records.
// Drafts and medicines with reminders turned off are skipped, and
// invalid or empty times are ignored so one bad record cannot break Home.
const expiredMedicines = computed(() =>
  meds.value.filter(med => med.active !== false && med.status !== "draft" && isExpired(med, today.value))
);
const doses = computed(() =>
  meds.value
    .filter((med) => med.active !== false && med.status !== "draft" && !isExpired(med, today.value))
    .flatMap((med) =>
      [...new Set(med.times || [])]
        .filter((time) => typeof time === "string" && TIME_PATTERN.test(time))
        .map((time) => {
          const hour = Number(time.split(":")[0]);
          const record = intake.value[intakeKey(med.id, time)] || {};

          return {
            id: med.id,
            key: intakeKey(med.id, time),
            name: med.name,
            // Scanned medicines show the instruction exactly as printed on the label.
            purpose: med.purpose || med.dosage_instruction || "",
            dosage:
              [med.manual?.amount, med.manual?.unit]
                .filter((v) => v != null && v !== "")
                .join(" ") ||
              
              "—",
            time,
            period: hour < 12 ? "Morning" : hour < 18 ? "Afternoon" : "Night",
            taken: !!record.taken,
            status: record.status || "",
            withFood:
              String(med.meal_instruction || "")
                .trim()
                .toLowerCase() === "with food",
            remindersEnabled: med.remindersEnabled !== false,
            takenAt: record.takenAt || null,
          };
        }),
    ),
);

const totalCount = computed(() => doses.value.length);

const takenCount = computed(
  () => doses.value.filter((med) => med.taken).length,
);

const missedCount = computed(
  () => doses.value.filter((m) => m.status === "missed").length,
);
const remainingCount = computed(
  () => totalCount.value - takenCount.value - missedCount.value,
);

const progressPercent = computed(() =>
  totalCount.value
    ? Math.round((takenCount.value / totalCount.value) * 100)
    : 0,
);

const circumference = 2 * Math.PI * 50;

// Donut segments: Taken, then Missed, then Remaining (background ring),
// each sized by its share of today's doses and stacked without overlap.
const segments = computed(() => {
  const total = totalCount.value || 1;

  const takenLength = (takenCount.value / total) * circumference;
  const missedLength = (missedCount.value / total) * circumference;

  return [
    {
      key: "taken",
      color: "#8b5cc7",
      dasharray: `${takenLength} ${circumference - takenLength}`,
      dashoffset: 0,
      show: takenCount.value > 0,
    },
    {
      key: "missed",
      color: "#e2a1a1",
      dasharray: `${missedLength} ${circumference - missedLength}`,
      dashoffset: -takenLength,
      show: missedCount.value > 0,
    },
  ];
});

function minutesUntil(time) {
  const [h, m] = time.split(":").map(Number);
  return (
    h * 60 + m - Number(clock.value.hour) * 60 - Number(clock.value.minute)
  );
}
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
function doseStatus(med) {
  return ({taken: "Taken", taken_late: "Taken Late", missed: "Missed"})[med.status] || (minutesUntil(med.time) <= -30 ? "Overdue" : "Pending");
}
/* ---------- Helpers ---------- */

function formatTime(time) {
  const [hour, minute] = time.split(":").map(Number);
  const period = hour >= 12 ? "PM" : "AM";

  return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${period}`;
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
          <h1 class="user-name">{{ displayName(user.name) }}!</h1>
        </div>
      </header>

      <section v-if="familyMembers.length" class="reminder-banner">
        <div class="reminder-text">
          <h2>Caring for your loved ones</h2>
          <p>Keep track of their medication and daily progress.</p>
        </div>
        <img :src="caregiver" alt="" class="reminder-image" />
      </section>
      <section v-else-if="!error" class="reminder-banner connection-banner">
        <div class="reminder-text">
          <h2>Care starts with a connection</h2>
          <p>Connect with your loved ones to monitor their medication and daily progress.</p>
        </div>
        <img :src="caregiver" alt="" class="reminder-image" />
        <div class="connection-steps">
          <h3>How to connect</h3>
          <ol>
            <li>Ask your family member to generate a pairing code in their Profile.</li>
            <li>Enter the 6-digit pairing code.</li>
            <li>Wait for your family member to approve your request.</li>
          </ol>
        </div>
        <button type="button" class="connect-button" @click="router.push({ path: '/caregiver/profile', query: { connect: 'true' } })">Enter Pairing Code</button>
      </section>
      <section v-if="familyMembers.length" class="family-selector" aria-label="Choose family member">
        <div class="section-head"><h2>My Family</h2><span class="family-count">{{ familyMembers.length }} connected</span></div>
        <div v-if="familyMembers.length" class="family-track">
          <button v-for="patient in familyMembers" :key="patient.id" type="button"
            class="family-card" :class="{ active: selectedPatientId === patient.id }"
            :aria-pressed="selectedPatientId === patient.id" @click="selectPatient(patient.id)">
            <span class="family-avatar">{{ (patient.name || '?').charAt(0).toUpperCase() }}</span>
            <span class="family-name">{{ displayName(patient.name) }}</span>
            <span class="family-state">{{ selectedPatientId === patient.id ? 'Viewing' : 'Select' }}</span>
          </button>
        </div>
      </section>
      <p v-if="error || intakeError" role="alert">{{ error || intakeError }}</p>
      <p v-else-if="!familyMembers.length" class="empty-schedule">Your family’s medication progress will appear here once connected.</p>
      <p v-else-if="familyMembers.length && !ready">Loading schedule...</p>
      <template v-if="ready">
      <section v-if="medicineAlerts.length" class="medicine-alerts" aria-label="Medicine alerts">
        <div class="medicine-alert-heading">
          <h2>Medicine Alerts</h2>
          <span>{{ medicineAlerts.length }} {{ medicineAlerts.length === 1 ? 'alert' : 'alerts' }}</span>
        </div>
        <p class="medicine-alert-patient">For {{ displayName(selectedPatient.name) }}</p>
        <button v-for="alert in medicineAlerts" :key="alert.key" type="button"
          class="medicine-alert" :class="alert.level"
          @click="router.push('/caregiver/medicines')">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">
            <circle cx="12" cy="12" r="9"/><path d="M12 7v6m0 4h.01"/>
          </svg>
          <span class="medicine-alert-copy">
            <strong>{{ alert.title }}{{ alert.items.length > 1 ? ` (${alert.items.length})` : '' }}</strong>
            <span v-if="!alert.items.some(item => item.detail)">{{ alert.items.map(item => item.name).join(', ') }}</span>
            <template v-else>
              <span v-for="item in alert.items" :key="item.id">{{ item.name }} — {{ item.detail }}</span>
            </template>
            <span v-if="alert.note">{{ alert.note }}</span>
          </span>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg>
        </button>
      </section>
      <!-- Today's progress -->
      <section class="progress-card">
        <h2>Today's Progress</h2>

        <div class="progress-content">
          <div class="progress-chart">
            <svg viewBox="0 0 120 120">
              <!-- Remaining ring (background) -->
              <circle
                cx="60"
                cy="60"
                r="50"
                fill="none"
                stroke="#e8ddf8"
                stroke-width="11"
              />

              <!-- Taken and Missed segments, stacked proportionally -->
              <circle
                v-for="segment in segments"
                :key="segment.key"
                v-show="segment.show"
                class="progress-ring"
                cx="60"
                cy="60"
                r="50"
                fill="none"
                :stroke="segment.color"
                stroke-width="11"
                :stroke-dasharray="segment.dasharray"
                :stroke-dashoffset="segment.dashoffset"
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
              <span class="stat-dot missed-dot"></span>
              <div>
                <strong>{{ missedCount }}</strong>
                <p>Missed</p>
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

      <section class="schedule">
        <div class="section-head">
          <h2>Today's Schedule</h2>
          <button class="see-all" @click="router.push('/caregiver/medicines')">
            View all
          </button>
        </div>

        <p v-if="!timeline.length" class="empty-schedule">{{ expiredMedicines.length ? "No eligible medicines scheduled. Check expired supplies in Medicines." : "No medicines scheduled yet." }}</p>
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
                    <div class="med-title">
                      <h3>{{ med.name }}</h3>
                      <span
                        class="status-pill"
                        :class="
                          doseStatus(med).toLowerCase().replaceAll(' ', '-')
                        "
                        >{{ doseStatus(med) }}</span
                      >
                    </div>
                    <p>{{ med.dosage }}</p>
                  </div>

                </div>
              </div>
            </div>
          </article>
        </div>
      </section>
      </template>
    </main>
  </div>
</template>
<style scoped>
.medicine-alerts { display: grid; gap: 10px; margin-bottom: 18px; }
.medicine-alert-heading { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.medicine-alert-heading h2 { margin: 0; font-size: 17px; font-weight: 600; color: var(--text); }
.medicine-alert-heading > span { font-size: 12px; color: var(--muted); }
.medicine-alert { width: 100%; display: flex; align-items: center; gap: 12px; padding: 14px; border: 0; border-radius: 14px; text-align: left; font: inherit; cursor: pointer; }
.medicine-alert.danger { background: #fdeaea; color: #9b2222; }
.medicine-alert.warning { background: #fff3df; color: #87520e; }
.medicine-alert svg { flex-shrink: 0; }
.medicine-alert-copy { flex: 1; min-width: 0; display: grid; gap: 4px; overflow-wrap: anywhere; }
.medicine-alert-copy strong { font-size: 14px; font-weight: 700; }
.medicine-alert-copy > span { font-size: 13px; line-height: 1.5; }


.medicine-alert-patient { margin: 0; font-size: 12px; color: var(--muted); }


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

.missed-dot {
  background: #e2a1a1;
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
  position: absolute;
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
.record-link {
  background: transparent;
  border: 0;
  color: var(--primary-dark);
  padding: 8px 0;
  font-size: 12px;
  text-decoration: underline;
}

.close-reminder {
  margin-left: auto;
  background: transparent;
  border: 0;
  color: white;
  font-size: 26px;
  cursor: pointer;
  min-width: 44px;
  min-height: 44px;
}
.reminder-dialog {
  position: relative;
}
.reminder-dialog .dialog-close {
  position: absolute;
  right: 8px;
  top: 4px;
  background: transparent;
  color: #513c70;
  font-size: 24px;
  padding: 4px 10px;
}
.reminder-dialog h2 {
  padding-right: 24px;
}
.intake-dialog {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 85%;
  overflow: auto;
}
.intake-dialog small {
  color: var(--muted);
}
.reminder-inner .meal-note {
  margin-top: 10px;
  color: #684398;
  font-weight: 600;
}
.med-details .overdue {
  color: #a34422;
  font-weight: 600;
}

.med-title {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
}
.status-pill {
  border-radius: 999px;
  padding: 3px 8px;
  font-size: 10px;
  font-weight: 600;
  line-height: 1.4;
}
.status-pill.pending {
  background: #fef3c7;
  color: #92400e;
}
.status-pill.taken {
  background: #dcfce7;
  color: #166534;
}
.status-pill.taken-late {
  background: #ffedd5;
  color: #c2410c;
}
.status-pill.overdue {
  background: #fee2e2;
  color: #b91c1c;
}
.status-pill.missed {
  background: #f3e8ff;
  color: #7e22ce;
}
.dose-check.missed {
  background: #dc2626;
  border-color: #dc2626;
  color: white;
}
.intake-overlay {
  align-items: end;
  padding: 0;
  grid-template-rows: minmax(0, 1fr);
}
.intake-dialog {
  width: min(100%, 480px);
  border-radius: 24px 24px 0 0;
  padding: 20px 20px max(24px, env(safe-area-inset-bottom));
  gap: 12px;
}
.sheet-handle {
  width: 40px;
  height: 4px;
  background: #d5cddd;
  border-radius: 8px;
  margin: 0 auto 8px;
}
.intake-option {
  display: flex;
  align-items: center;
  gap: 12px;
  border: 1px solid #e8ddf8;
  padding: 14px;
  border-radius: 12px;
  cursor: pointer;
}
.intake-option input {
  accent-color: #8053b6;
  width: 20px;
  height: 20px;
  flex-shrink: 0;
}
.intake-option small {
  display: block;
  margin-top: 4px;
}
.intake-actions {
  display: flex;
  gap: 10px;
}
.intake-actions button {
  flex: 1;
  min-width: 0;
  min-height: 44px;
}
.intake-actions .save-intake {
  background: #8053b6;
  color: white;
  border: 1px solid #8053b6;
}
.intake-actions .undo-intake {
  background: white;
  color: #b91c1c;
  border: 1px solid #b91c1c;
}
.intake-actions button:disabled {
  opacity: 0.5;
  cursor: default;
}
.sheet-enter-active,
.sheet-leave-active {
  transition: opacity 0.25s ease;
}
.sheet-enter-active .intake-dialog,
.sheet-leave-active .intake-dialog {
  transition: transform 0.25s ease;
}
.sheet-enter-from,
.sheet-leave-to {
  opacity: 0;
}
.sheet-enter-from .intake-dialog,
.sheet-leave-to .intake-dialog {
  transform: translateY(100%);
}

 .family-selector { margin-bottom: 20px; }
.family-count { font-size: 11px; color: var(--muted); }
.family-track { display: flex; gap: 10px; overflow-x: auto; padding: 4px 3px 10px; scroll-snap-type: x proximity; scrollbar-width: thin; scrollbar-color: #d5c2ed transparent; }
.family-card { flex: 0 0 112px; min-width: 0; display: flex; flex-direction: column; align-items: center; gap: 7px; padding: 12px 8px; border: 1.5px solid var(--border); border-radius: 16px; background: white; color: var(--text); font: inherit; cursor: pointer; scroll-snap-align: start; }
.family-card.active { border-color: #8b5cc7; background: #f5effc; box-shadow: 0 2px 6px #8b5cc71a; }
.family-avatar { width: 46px; height: 46px; border-radius: 50%; display: grid; place-items: center; background: #e8ddf8; color: #684398; font-size: 20px; font-weight: 700; }
.family-card.active .family-avatar { background: #8b5cc7; color: white; }
.family-name { font-size: 12px; font-weight: 600; overflow-wrap: anywhere; text-align: center; }
.family-state { font-size: 10px; color: var(--muted); }
.family-card.active .family-state { color: #684398; font-weight: 600; }

.connection-banner { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: 12px; min-height: 0; }
.connection-banner .reminder-text { width: auto; min-width: 0; }
.connection-banner .reminder-image { position: static; width: 120%; height: 180px; object-fit: contain; object-position: center; justify-self: center; transform: translateX(-10px); }
.connection-steps { grid-column: 1 / -1; border-top: 1px solid #d5c5e9; padding-top: 12px; color: #75628e; }
.connection-steps h3 { margin: 0 0 8px; font-size: 13px; color: #684398; }
.connection-steps ol { margin: 0; padding-left: 20px; font-size: 12px; line-height: 1.6; }
.connection-steps li + li { margin-top: 6px; }
.connection-banner .connect-button { grid-column: 1 / -1; width: 100%; margin-top: 0; box-sizing: border-box; font-size: 13px;}
.connect-button { margin-top: 12px; padding: 10px 12px; border: 0; border-radius: 10px; background: #8053b6; color: white; font: inherit; font-size: 11px; font-weight: 600; cursor: pointer; min-height: 40px; }
</style>
