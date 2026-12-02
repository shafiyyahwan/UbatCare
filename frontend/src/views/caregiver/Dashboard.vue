<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import {
  addDoc,
  arrayUnion,
  collection,
  deleteDoc,
  doc,
  getDoc,
  getDocs,
  onSnapshot,
  orderBy,
  query,
  updateDoc,
  where,
} from "firebase/firestore";
import { auth, db } from "../../firebase";

const router = useRouter();

/* ---------- Caregiver identity ---------- */

const caregiverName = ref("");

/* ---------- Date and greeting ---------- */

const now = ref(new Date());
let timer;

onMounted(() => {
  timer = setInterval(() => {
    now.value = new Date();
  }, 1000);
});

onUnmounted(() => clearInterval(timer));

const currentDate = computed(() =>
  now.value.toLocaleDateString("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  }),
);

const greeting = computed(() => {
  const hour = now.value.getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
});

/* ---------- Account linking ---------- */

const pairingCode = ref("");
const linking = ref(false);
const linkError = ref("");
const linkSuccess = ref("");

/* ---------- Linked patients (switcher) ---------- */

const linkedPatients = ref([]);
const selectedPatientId = ref("");
const loadingPatients = ref(true);

let unsubscribePatients = null;

onMounted(() => {
  auth.onAuthStateChanged(async (user) => {
    if (unsubscribePatients) {
      unsubscribePatients();
      unsubscribePatients = null;
    }

    if (!user) {
      linkedPatients.value = [];
      loadingPatients.value = false;
      return;
    }

    // Load caregiver's own profile for the greeting.
    try {
      const caregiverDoc = await getDoc(doc(db, "users", user.uid));
      if (caregiverDoc.exists()) {
        caregiverName.value = caregiverDoc.data().name || "";
      }
    } catch {
      caregiverName.value = "";
    }

    const patientsQuery = query(
      collection(db, "users"),
      where("linkedPatients", "array-contains", user.uid),
      where("role", "==", "elderly"),
    );

    loadingPatients.value = true;
    unsubscribePatients = onSnapshot(
      patientsQuery,
      (snapshot) => {
        linkedPatients.value = snapshot.docs.map((d) => ({
          id: d.id,
          ...d.data(),
        }));
        loadingPatients.value = false;

        if (
          selectedPatientId.value &&
          !linkedPatients.value.some((p) => p.id === selectedPatientId.value)
        ) {
          selectedPatientId.value = "";
        }
      },
      () => {
        loadingPatients.value = false;
      },
    );
  });
});

onUnmounted(() => {
  if (unsubscribePatients) unsubscribePatients();
});

watch(selectedPatientId, () => {
  closeMedModal();
});

async function linkPatient() {
  linkError.value = "";
  linkSuccess.value = "";

  const code = pairingCode.value.trim();
  if (!/^\d{6}$/.test(code)) {
    linkError.value = "Please enter a 6-digit pairing code.";
    return;
  }

  const currentUser = auth.currentUser;
  if (!currentUser) {
    linkError.value = "You are signed out. Please sign in again.";
    return;
  }

  if (linkedPatients.value.some((p) => p.pairingCode === code)) {
    linkError.value = "You are already connected to this family member.";
    return;
  }

  linking.value = true;

  try {
    const resultsQuery = query(
      collection(db, "users"),
      where("pairingCode", "==", code),
      where("role", "==", "elderly"),
    );
    const snapshot = await getDocs(resultsQuery);

    if (snapshot.empty) {
      linkError.value = "No family member found with that code. Please check and try again.";
      return;
    }

    const patientDoc = snapshot.docs[0];
    const patientId = patientDoc.id;
    const patientName = patientDoc.data().name || "patient";

    if (patientId === currentUser.uid) {
      linkError.value = "You cannot link your own account.";
      return;
    }
  } catch (err) {
    if (err?.code === "permission-denied") {
      linkError.value =
        "Connection blocked by app settings. Please try again later.";
      return;
    }
    linkError.value =
      "Linking failed. Please check your connection and try again.";
    return;
  }

  try {
    await updateDoc(doc(db, "users", currentUser.uid), {
      linkedPatients: arrayUnion(patientId),
    });
    await updateDoc(doc(db, "users", patientId), {
      linkedPatients: arrayUnion(currentUser.uid),
    });

    linkSuccess.value = `You are now connected with ${patientName}!`;
    pairingCode.value = "";
  } catch (err) {
    if (err?.code === "permission-denied") {
      linkError.value =
        "Connection blocked by app settings. Please try again later.";
    } else {
      linkError.value =
        "Linking failed. Please check your connection and try again.";
    }
  } finally {
    linking.value = false;
  }
}

const selectedPatient = computed(() =>
  linkedPatients.value.find((p) => p.id === selectedPatientId.value) || null,
);

function patientInitial(patient) {
  return (patient?.name || "?").charAt(0).toUpperCase();
}

/* ---------- Navigation ---------- */

const activeTab = ref("home");

const navItems = [
  { id: "home", label: "Home" },
  { id: "medicines", label: "Medicines" },
  { id: "history", label: "History" },
];

/* ---------- Medication management ---------- */

const meds = ref([]);
const loadingMeds = ref(false);

let unsubscribeMeds = null;

watch(selectedPatientId, (elderlyId) => {
  if (unsubscribeMeds) {
    unsubscribeMeds();
    unsubscribeMeds = null;
  }

  meds.value = [];

  if (!elderlyId) return;

  loadingMeds.value = true;
  const medsQuery = query(
    collection(db, "medications"),
    where("elderlyId", "==", elderlyId),
  );
  unsubscribeMeds = onSnapshot(
    medsQuery,
    (snapshot) => {
      meds.value = snapshot.docs
        .map((d) => ({ id: d.id, ...d.data() }))
        .filter((m) => m.active !== false)
        .sort((a, b) => (a.name || "").localeCompare(b.name || ""));
      loadingMeds.value = false;
    },
    () => {
      loadingMeds.value = false;
    },
  );
});

onUnmounted(() => {
  if (unsubscribeMeds) unsubscribeMeds();
});

const lowStockMeds = computed(() =>
  meds.value.filter(
    (m) =>
      Number(m.remainingQuantity ?? 0) <= Number(m.refillThreshold ?? 0),
  ),
);

/* ---------- Add / edit medication modal ---------- */

const medModal = ref(false);
const editingMedId = ref(null);
const medSaving = ref(false);
const medError = ref("");

const medForm = ref({
  name: "",
  dosage: "",
  scheduleTimes: "",
  instructions: "",
  totalQuantity: "",
  remainingQuantity: "",
  refillThreshold: "",
});

function openMedModal(med = null) {
  editingMedId.value = med?.id || null;
  medError.value = "";

  medForm.value = med
    ? {
        name: med.name || "",
        dosage: med.dosage || "",
        scheduleTimes: (med.scheduleTimes || []).join(", "),
        instructions: med.instructions || "",
        totalQuantity: med.totalQuantity ?? "",
        remainingQuantity: med.remainingQuantity ?? "",
        refillThreshold: med.refillThreshold ?? "",
      }
    : {
        name: "",
        dosage: "",
        scheduleTimes: "",
        instructions: "",
        totalQuantity: "",
        remainingQuantity: "",
        refillThreshold: "",
      };

  medModal.value = true;
}

function closeMedModal() {
  medModal.value = false;
  editingMedId.value = null;
  scanResult.value = null;
  scanning.value = false;
  scanError.value = "";
}

function parseScheduleTimes(raw) {
  return raw
    .split(/[,\s]+/)
    .map((t) => t.trim())
    .filter((t) => /^([01]\d|2[0-3]):[0-5]\d$/.test(t));
}

async function saveMed() {
  medError.value = "";

  const f = medForm.value;
  const times = parseScheduleTimes(f.scheduleTimes);

  if (!f.name.trim() || !f.dosage.trim()) {
    medError.value = "Please fill in the medicine name and dosage.";
    return;
  }
  if (!times.length) {
    medError.value =
      "Enter at least one valid schedule time in 24h format, e.g. 08:00, 20:00.";
    return;
  }

  const currentUser = auth.currentUser;
  if (!currentUser || !selectedPatientId.value) {
    medError.value = "Please choose a family member first.";
    return;
  }

  medSaving.value = true;

  const payload = {
    elderlyId: selectedPatientId.value,
    caregiverId: currentUser.uid,
    name: f.name.trim(),
    dosage: f.dosage.trim(),
    scheduleTimes: times,
    instructions: f.instructions.trim(),
    totalQuantity: Number(f.totalQuantity) || 0,
    remainingQuantity: Number(f.remainingQuantity) || 0,
    refillThreshold: Number(f.refillThreshold) || 0,
  };

  try {
    if (editingMedId.value) {
      await updateDoc(doc(db, "medications", editingMedId.value), payload);
    } else {
      payload.active = true;
      payload.createdAt = new Date().toISOString();
      await addDoc(collection(db, "medications"), payload);
    }
    medModal.value = false;
  } catch {
    medError.value = "Could not save. Please try again.";
  } finally {
    medSaving.value = false;
  }
}

async function removeMed(med) {
  if (!window.confirm(`Remove "${med.name}" from ${selectedPatient.value?.name || "their"}'s medicine list?`)) {
    return;
  }

  try {
    // Soft delete keeps history intact.
    await updateDoc(doc(db, "medications", med.id), { active: false });
  } catch {
    window.alert("Could not remove the medication. Please try again.");
  }
}

/* ---------- AI label scanner ---------- */

const scanning = ref(false);
const scanError = ref("");
const scanResult = ref(null);
const scanFile = ref(null);

function onScanFileChange(event) {
  scanFile.value = event.target.files?.[0] || null;
  scanError.value = "";
}

async function scanLabel() {
  scanError.value = "";
  scanResult.value = null;

  if (!scanFile.value) {
    scanError.value = "Choose a medicine label photo first.";
    return;
  }

  const currentUser = auth.currentUser;
  if (!currentUser) {
    scanError.value = "You are signed out. Please sign in again.";
    return;
  }

  scanning.value = true;

  try {
    const token = await currentUser.getIdToken();
    const formData = new FormData();
    formData.append("image", scanFile.value);

    const response = await fetch(
      "http://localhost:5000/api/caregiver/scan-label",
      {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: formData,
      },
    );

    if (!response.ok) {
      throw new Error(`Scanner responded with ${response.status}`);
    }

    const data = await response.json();

    scanResult.value = data;
    medForm.value.name = data.name || medForm.value.name;
    medForm.value.dosage = data.dosage || medForm.value.dosage;
    medForm.value.instructions = data.instructions || medForm.value.instructions;
    if (Array.isArray(data.scheduleTimes) && data.scheduleTimes.length) {
      medForm.value.scheduleTimes = data.scheduleTimes.join(", ");
    }
    if (data.totalQuantity != null) {
      medForm.value.totalQuantity = data.totalQuantity;
    }
    if (data.refillThreshold != null) {
      medForm.value.refillThreshold = data.refillThreshold;
    }
  } catch (err) {
    scanError.value =
      err.message?.includes("Failed to fetch")
        ? "Cannot reach the scanner service. Is the backend running on port 5000?"
        : "Scanning failed. Please verify the label photo and try again.";
  } finally {
    scanning.value = false;
  }
}

/* ---------- Live adherence and history ---------- */

const doseLogs = ref([]);
const loadingLogs = ref(false);

let unsubscribeLogs = null;

watch(selectedPatientId, (elderlyId) => {
  if (unsubscribeLogs) {
    unsubscribeLogs();
    unsubscribeLogs = null;
  }

  doseLogs.value = [];

  if (!elderlyId) return;

  loadingLogs.value = true;
  const logsQuery = query(
    collection(db, "dose_logs"),
    where("elderlyId", "==", elderlyId),
    orderBy("takenAt", "desc"),
  );
  unsubscribeLogs = onSnapshot(
    logsQuery,
    (snapshot) => {
      doseLogs.value = snapshot.docs.map((d) => ({
        id: d.id,
        ...d.data(),
      }));
      loadingLogs.value = false;
    },
    () => {
      loadingLogs.value = false;
    },
  );
});

onUnmounted(() => {
  if (unsubscribeLogs) unsubscribeLogs();
});

function formatLogTime(value) {
  if (!value) return "—";
  const date = value.toDate ? value.toDate() : new Date(value);
  return date.toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function logStatus(log) {
  return (log.status || (log.takenAt ? "TAKEN" : "PENDING")).toUpperCase();
}

const adherenceStats = computed(() => {
  const taken = doseLogs.value.filter((l) => logStatus(l) === "TAKEN").length;
  const pending = doseLogs.value.filter((l) => logStatus(l) === "PENDING").length;
  const missed = doseLogs.value.filter((l) => logStatus(l) === "MISSED").length;
  const total = doseLogs.value.length;

  return {
    taken,
    pending,
    missed,
    total,
    percent: total ? Math.round((taken / total) * 100) : 0,
  };
});

function formatSchedule(times) {
  return (times || [])
    .map((t) => {
      const [hour, minute] = t.split(":").map(Number);
      const period = hour >= 12 ? "PM" : "AM";
      return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${period}`;
    })
    .join(", ");
}

/* ---------- Sign out ---------- */

function signOut() {
  auth.signOut();
  router.push("/login");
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
          <h1 class="user-name">{{ caregiverName || "Caregiver" }}!</h1>
        </div>

        <button class="avatar" aria-label="Sign out" @click="signOut">
          {{ (caregiverName || "C").charAt(0).toUpperCase() }}
        </button>
      </header>

      <!-- Account linking banner -->
      <section class="reminder-banner">
        <div class="reminder-text">
          <h2>Connect to a Family Member</h2>
          <p>Ask your parent or loved one for the 6-digit code on their app, and type it here.</p>
        </div>

        <form class="link-form" @submit.prevent="linkPatient" novalidate>
          <input
            v-model="pairingCode"
            type="text"
            inputmode="numeric"
            maxlength="6"
            placeholder="e.g. 483920"
            aria-label="Connection code"
            :disabled="linking"
          />
          <button type="submit" class="banner-btn" :disabled="linking">
            {{ linking ? "Connecting..." : "Connect" }}
          </button>
        </form>

        <p v-if="linkError" class="banner-error" role="alert">{{ linkError }}</p>
        <p v-if="linkSuccess" class="banner-success" role="status">{{ linkSuccess }}</p>
      </section>

      <!-- Patient switcher pills -->
      <section class="section">
        <div class="section-head">
          <h2>My Family</h2>
          <span class="count-badge">{{ linkedPatients.length }}</span>
        </div>

        <p v-if="loadingPatients" class="empty">Loading family members...</p>

        <p v-else-if="linkedPatients.length === 0" class="empty">
          No family members connected yet. Type their 6-digit code above to
          connect with them.
        </p>

        <div v-else class="pill-row">
          <button
            v-for="patient in linkedPatients"
            :key="patient.id"
            type="button"
            class="patient-pill"
            :class="{ active: patient.id === selectedPatientId }"
            :aria-pressed="patient.id === selectedPatientId"
            @click="selectedPatientId = patient.id"
          >
            <span class="pill-avatar">{{ patientInitial(patient) }}</span>
            {{ patient.name || "Family member" }}
          </button>
        </div>
      </section>

      <template v-if="selectedPatient">

        <!-- HOME TAB: overview -->
        <template v-if="activeTab === 'home'">
          <!-- Progress -->
          <section class="progress-card">
            <h2>How is {{ selectedPatient.name || "they" }} doing?</h2>

            <div class="progress-content">
              <div class="progress-info">
                <div class="progress-stat">
                  <span class="stat-dot taken-dot"></span>
                  <div>
                    <strong>{{ adherenceStats.taken }}</strong>
                    <p>Taken</p>
                  </div>
                </div>

                <div class="progress-stat">
                  <span class="stat-dot pending-dot"></span>
                  <div>
                    <strong>{{ adherenceStats.pending }}</strong>
                    <p>Pending</p>
                  </div>
                </div>

                <div class="progress-stat">
                  <span class="stat-dot missed-dot"></span>
                  <div>
                    <strong>{{ adherenceStats.missed }}</strong>
                    <p>Missed</p>
                  </div>
                </div>
              </div>
            </div>

            <p class="progress-message">
              {{ adherenceStats.percent }}% of their recorded doses were taken
            </p>
          </section>

          <!-- Low stock alerts -->
          <section v-if="lowStockMeds.length" class="compact-reminder">
            <div class="reminder-heading">
              <svg
                width="22"
                height="22"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
              >
                <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4" />
              </svg>
              Running Low on Medicine
            </div>
            <div class="reminder-inner" aria-live="polite">
              <p v-for="med in lowStockMeds" :key="med.id">
                <strong>{{ med.name }}</strong>
                — only {{ med.remainingQuantity }} left. Time to buy more
                (alert at {{ med.refillThreshold }}).
              </p>
            </div>
          </section>

          <!-- Today's schedule preview -->
          <section class="schedule">
            <div class="section-head">
              <h2>Today's Medicines</h2>
              <button class="see-all" @click="activeTab = 'medicines'">
                Manage
              </button>
            </div>

            <p v-if="loadingMeds" class="empty">Loading medicines...</p>

            <div v-else-if="meds.length === 0" class="empty">
              No medicines added yet for {{ selectedPatient.name || "them" }}.
              Add one from the Medicines tab.
            </div>

            <div v-else class="med-list">
              <article v-for="med in meds.slice(0, 3)" :key="med.id" class="med-card">
                <div class="med-icon">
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
                    <path d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z" />
                    <path d="m8.5 8.5 7 7" />
                  </svg>
                </div>

                <div class="med-details">
                  <h3>{{ med.name }}</h3>
                  <p>{{ med.dosage }}</p>
                  <p class="med-time">{{ formatSchedule(med.scheduleTimes) }}</p>
                </div>

                <span
                  v-if="Number(med.remainingQuantity ?? 0) <= Number(med.refillThreshold ?? 0)"
                  class="status status-low"
                >
                  Buy more
                </span>
              </article>
            </div>
          </section>
        </template>

        <!-- MEDICINES TAB: full management -->
        <section v-if="activeTab === 'medicines'" class="schedule">
          <div class="section-head">
            <h2>Their Medicines</h2>
            <button class="see-all" @click="openMedModal()">
              + Add Medicine
            </button>
          </div>

          <p v-if="loadingMeds" class="empty">Loading medicines...</p>

          <p v-else-if="meds.length === 0" class="empty">
            No medicines yet. Use the button above to add one for
            {{ selectedPatient.name || "them" }}.
          </p>

          <div v-else class="med-list">
            <article
              v-for="med in meds"
              :key="med.id"
              class="med-card"
            >
              <div class="med-icon">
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
                  <path d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z" />
                  <path d="m8.5 8.5 7 7" />
                </svg>
              </div>

              <div class="med-details">
                <h3>{{ med.name }}</h3>
                <p>{{ med.dosage }}</p>
                <p class="med-time">{{ formatSchedule(med.scheduleTimes) }}</p>
                <p v-if="med.instructions">{{ med.instructions }}</p>
                <p class="med-stock">
                  Left in supply: {{ med.remainingQuantity }} of {{ med.totalQuantity }}
                </p>
              </div>

              <div class="med-actions">
                <span
                  v-if="Number(med.remainingQuantity ?? 0) <= Number(med.refillThreshold ?? 0)"
                  class="status status-low"
                >
                  Low
                </span>
                <button class="ghost-btn" @click="openMedModal(med)">Edit</button>
                <button class="ghost-btn danger" @click="removeMed(med)">Remove</button>
              </div>
            </article>
          </div>
        </section>

        <!-- HISTORY TAB: live adherence -->
        <section v-if="activeTab === 'history'" class="tab-page">
          <h1>Medicine Log</h1>
          <p class="page-description">
            See when {{ selectedPatient.name || "they" }} took their medicine.
          </p>

          <p v-if="loadingLogs" class="empty">Loading records...</p>

          <p v-else-if="doseLogs.length === 0" class="empty">
            No records yet. Once your family member takes their medicine, it will appear here.
          </p>

          <div v-else class="med-list">
            <article v-for="log in doseLogs" :key="log.id" class="med-card">
              <div class="med-details">
                <h3>{{ log.medName || log.medicationName || "Medicine taken" }}</h3>
                <p v-if="log.scheduledTime">Planned time: {{ log.scheduledTime }}</p>
                <p>Taken at: {{ formatLogTime(log.takenAt) }}</p>
              </div>

              <span
                class="status"
                :class="{
                  'status-taken': logStatus(log) === 'TAKEN',
                  'status-pending': logStatus(log) === 'PENDING',
                  'status-low': logStatus(log) === 'MISSED',
                }"
              >
                {{ logStatus(log) }}
              </span>
            </article>
          </div>
        </section>
      </template>

      <!-- No patient linked yet: tabs still respond with guidance -->
      <template v-if="!selectedPatient">
        <section v-if="activeTab === 'medicines'" class="tab-page">
          <h1>Their Medicines</h1>
          <p class="page-description">Choose a family member to manage their medicines.</p>
          <p class="empty">
            No family member selected yet. Connect with their 6-digit code above,
            then tap their name under My Family.
          </p>
        </section>

        <section v-else-if="activeTab === 'history'" class="tab-page">
          <h1>Medicine Log</h1>
          <p class="page-description">Choose a family member to see their medicine log.</p>
          <p class="empty">
            No family member selected yet. Connect with their 6-digit code above,
            then tap their name under My Family.
          </p>
        </section>
      </template>


    </main>

    <!-- Add / edit medication modal -->
    <div v-if="medModal" class="reminder-overlay" role="dialog" aria-label="Medicine form">
      <div class="reminder-dialog med-dialog">
        <div class="dialog-head">
          <h2>{{ editingMedId ? "Edit Medicine" : "Add a Medicine" }}</h2>
          <button class="dialog-close" aria-label="Close" @click="closeMedModal">×</button>
        </div>

        <!-- AI label scanner -->
        <div class="scan-box">
          <h3>Scan the Label</h3>
          <p>Take a photo of the medicine box or label, and we'll fill in the details for you to check.</p>

          <input
            type="file"
            accept="image/*"
            capture="environment"
            aria-label="Medicine label photo"
            @change="onScanFileChange"
          />

          <button class="dialog-btn" type="button" :disabled="scanning" @click="scanLabel">
            {{ scanning ? "Scanning..." : "Scan" }}
          </button>

          <p v-if="scanError" class="banner-error dark">{{ scanError }}</p>
          <p v-if="scanResult" class="banner-success dark">
            Done! Please check the details below and correct anything if needed.
          </p>
        </div>

        <form @submit.prevent="saveMed" novalidate>
          <div class="dialog-field">
            <label for="med-name">Name</label>
            <input id="med-name" v-model="medForm.name" type="text" placeholder="Medicine name" />
          </div>

          <div class="dialog-field">
            <label for="med-dosage">Dosage</label>
            <input id="med-dosage" v-model="medForm.dosage" type="text" placeholder="e.g. 500 mg · 1 tablet" />
          </div>

          <div class="dialog-field">
            <label for="med-times">Times they take it (e.g. 08:00, 20:00)</label>
            <input id="med-times" v-model="medForm.scheduleTimes" type="text" placeholder="e.g. 08:00, 20:00" />
          </div>

          <div class="dialog-field">
            <label for="med-instructions">Instructions</label>
            <input id="med-instructions" v-model="medForm.instructions" type="text" placeholder="e.g. After food" />
          </div>

          <div class="dialog-grid">
            <div class="dialog-field">
              <label for="med-total">How many they have</label>
              <input id="med-total" v-model="medForm.totalQuantity" type="number" min="0" placeholder="30" />
            </div>

            <div class="dialog-field">
              <label for="med-remaining">Amount left</label>
              <input id="med-remaining" v-model="medForm.remainingQuantity" type="number" min="0" placeholder="12" />
            </div>

            <div class="dialog-field">
              <label for="med-threshold">Alert me at</label>
              <input id="med-threshold" v-model="medForm.refillThreshold" type="number" min="0" placeholder="5" />
            </div>
          </div>

          <p v-if="medError" class="banner-error dark" role="alert">{{ medError }}</p>

          <button type="submit" class="dialog-btn wide" :disabled="medSaving">
            {{ medSaving ? "Saving..." : editingMedId ? "Save Changes" : "Add Medicine" }}
          </button>
        </form>
      </div>
    </div>

    <!-- Fixed bottom navigation -->
    <nav class="bottom-nav" aria-label="Main navigation">
      <button
        v-for="item in navItems"
        :key="item.id"
        type="button"
        class="nav-item"
        :class="{ active: activeTab === item.id }"
        :aria-current="activeTab === item.id ? 'page' : undefined"
        @click="activeTab = item.id"
      >
        <div class="nav-icon">
          <svg
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <!-- Home -->
            <template v-if="item.id === 'home'">
              <path d="m3 10 9-7 9 7" />
              <path d="M5 9v12h14V9" />
              <path d="M9 21v-7h6v7" />
            </template>

            <!-- Medicines -->
            <template v-else-if="item.id === 'medicines'">
              <path d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z" />
              <path d="m8.5 8.5 7 7" />
            </template>

            <!-- History -->
            <template v-else>
              <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
              <path d="M3 3v5h5" />
              <path d="M12 7v5l3 2" />
            </template>
          </svg>
        </div>

        <span>{{ item.label }}</span>
      </button>
    </nav>
  </div>
</template>

<style scoped>
/* ---------- Layout ---------- */

.dashboard {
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

/* ---------- Linking banner (reminder-banner mirror) ---------- */

.reminder-banner {
  position: relative;
  padding: 18px;
  margin-bottom: 18px;
  border-radius: 20px;
  background: #e8ddf8;
}

.reminder-text h2 {
  margin: 0 0 8px;
  font-size: 16px;
  line-height: 1.5;
  font-weight: 700;
  color: var(--primary-dark);
}

.reminder-text p {
  margin: 0 0 12px;
  font-size: 11px;
  line-height: 1.6;
  color: #75628e;
}

.link-form {
  display: flex;
  gap: 8px;
}

.link-form input {
  flex: 1;
  min-width: 0;
  height: 44px;
  padding: 0 12px;
  border: 1px solid var(--border);
  border-radius: 11px;
  background: #faf8fd;
  color: var(--text);
  font-size: 15px;
  letter-spacing: 2px;
  outline: none;
  transition: 0.2s ease;
}

.link-form input:focus {
  border-color: var(--primary-dark);
  box-shadow: 0 0 0 3px rgba(139, 92, 199, 0.1);
}

.banner-btn {
  min-height: 44px;
  padding: 10px 18px;
  border: none;
  border-radius: 12px;
  background: var(--primary);
  color: white;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(139, 92, 199, 0.2);
  transition: 0.2s ease;
}

.banner-btn:hover {
  background: var(--primary-dark);
}

.banner-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.banner-error,
.banner-success {
  margin: 10px 0 0;
  font-size: 12px;
  line-height: 1.5;
}

.banner-error {
  color: var(--danger);
}

.banner-error.dark {
  color: #b32424;
}

.banner-success {
  color: var(--success);
}

.banner-success.dark {
  color: #258647;
}

/* ---------- Sections ---------- */

.section {
  margin-bottom: 20px;
}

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

.count-badge {
  min-width: 22px;
  padding: 3px 8px;
  border-radius: 999px;
  background: var(--lavender);
  color: var(--primary-dark);
  font-size: 11px;
  font-weight: 600;
  text-align: center;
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

.empty {
  padding: 16px;
  border: 1px dashed var(--border);
  border-radius: 16px;
  background: var(--surface);
  font-size: 12px;
  color: var(--muted);
}


/* ---------- Patient switcher pills (role-picker mirror) ---------- */

.pill-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.patient-pill {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 8px 14px 8px 8px;
  border: 1.5px solid var(--border);
  border-radius: 999px;
  background: #faf8fd;
  color: var(--muted);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: 0.2s ease;
}

.patient-pill.active {
  border-color: var(--primary);
  background: var(--lavender);
  color: var(--primary-dark);
  font-weight: 600;
}

.pill-avatar {
  width: 30px;
  height: 30px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--lavender);
  color: var(--primary-dark);
  font-size: 13px;
  font-weight: 600;
}

.patient-pill.active .pill-avatar {
  background: white;
}

/* ---------- Adherence progress (progress-card mirror) ---------- */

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

.progress-info {
  display: flex;
  gap: 24px;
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

.pending-dot {
  background: var(--lavender);
}

.missed-dot {
  background: var(--danger);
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

/* ---------- Low stock compact reminder (compact-reminder mirror) ---------- */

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

/* ---------- Medication cards (med-card mirror) ---------- */

.med-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.med-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: white;
}

.med-icon {
  width: 43px;
  height: 43px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  background: var(--lavender);
  color: var(--primary-dark);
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

.med-details .med-time {
  color: var(--primary-dark);
  font-weight: 500;
}

.med-details .med-stock {
  color: var(--text);
}

.med-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 6px;
  flex-shrink: 0;
}

.status {
  flex-shrink: 0;
  padding: 7px 10px;
  border-radius: 8px;
  font-size: 10px;
  font-weight: 600;
}

.status-taken {
  background: #e5f6e9;
  color: #258647;
}

.status-pending {
  background: #fff2d9;
  color: #986300;
}

.status-low {
  background: #fdeaea;
  color: var(--danger);
}

.ghost-btn {
  padding: 6px 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: white;
  color: var(--primary-dark);
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
  transition: 0.2s ease;
}

.ghost-btn:hover {
  border-color: var(--primary);
  background: var(--lavender);
}

.ghost-btn.danger {
  color: var(--danger);
}

/* ---------- History tab ---------- */

.tab-page h1 {
  margin: 0 0 10px;
  font-size: 23px;
  color: var(--text);
}

.page-description {
  margin-bottom: 20px;
  font-size: 13px;
  color: var(--muted);
}

/* ---------- Modal (reminder-overlay/dialog mirror) ---------- */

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
  max-height: 100%;
  overflow-y: auto;
}

.med-dialog {
  width: min(360px, 100%);
}

.dialog-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.dialog-head h2 {
  margin: 0;
  font-size: 20px;
}

.dialog-close {
  border: none;
  background: transparent;
  color: var(--muted);
  font-size: 22px;
  line-height: 1;
  cursor: pointer;
  padding: 4px 8px;
}

.scan-box {
  padding: 14px;
  margin-bottom: 14px;
  border-radius: 16px;
  background: var(--lavender);
}

.scan-box h3 {
  margin: 0 0 4px;
  font-size: 14px;
  color: var(--primary-dark);
}

.scan-box p {
  margin: 0 0 10px;
  font-size: 11px;
  color: #75628e;
}

.scan-box input[type="file"] {
  width: 100%;
  font-size: 11px;
  color: var(--muted);
  margin-bottom: 10px;
}

.dialog-field {
  margin-bottom: 10px;
}

.dialog-field label {
  display: block;
  margin-bottom: 6px;
  font-size: 12px;
  font-weight: 500;
  color: var(--text);
}

.dialog-field input {
  width: 100%;
  height: 44px;
  padding: 0 12px;
  border: 1px solid var(--border);
  border-radius: 11px;
  background: #faf8fd;
  color: var(--text);
  font-size: 13px;
  outline: none;
  transition: 0.2s ease;
}

.dialog-field input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(139, 92, 199, 0.1);
}

.dialog-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}

.dialog-btn {
  min-height: 44px;
  padding: 10px 16px;
  border: none;
  border-radius: 12px;
  background: var(--primary);
  color: white;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(139, 92, 199, 0.2);
  transition: 0.2s ease;
}

.dialog-btn:hover {
  background: var(--primary-dark);
}

.dialog-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.dialog-btn.wide {
  width: 100%;
  margin-top: 6px;
}

/* ---------- Fixed bottom navbar (bottom-nav mirror) ---------- */

.bottom-nav {
  flex-shrink: 0;
  display: flex;
  justify-content: space-around;
  gap: 2px;
  padding: 8px 6px;
  background: white;
  border-top: 1px solid var(--border);
  box-shadow: 0 -4px 18px rgba(112, 66, 173, 0.05);
}

.nav-item {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 4px 0;
  border: none;
  background: transparent;
  color: var(--muted);
  font-size: 10px;
  font-weight: 500;
  cursor: pointer;
}

.nav-icon {
  width: 48px;
  height: 35px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  transition: 0.2s ease;
}

.nav-item.active {
  color: var(--primary-dark);
  font-weight: 600;
}

.nav-item.active .nav-icon {
  background: var(--lavender);
}

/* ---------- Accessibility ---------- */

button:focus-visible,
input:focus-visible {
  outline: 3px solid var(--primary-dark);
  outline-offset: 3px;
}

@media (prefers-reduced-motion: reduce) {
  * {
    transition: none !important;
  }
}

@media (max-width: 500px) {
  .link-form input,
  .dialog-field input {
    font-size: 16px;
  }
}
</style>
