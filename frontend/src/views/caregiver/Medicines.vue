
<script setup>
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { useFamily } from "../../composables/useFamily";
import FamilySelector from "../../components/FamilySelector.vue";

const router = useRouter();

const { selectedPatient, meds } = useFamily();

const showAddSheet = ref(false);

const isConnected = computed(
  () => selectedPatient.value?.status === "connected"
);

const patientName = computed(
  () => selectedPatient.value?.name || "them"
);

watch(
  () => selectedPatient.value?.id,
  () => {
    showAddSheet.value = false;
  }
);

/* ---------- Add medicine ---------- */

function startScan() {
  if (!isConnected.value) return;

  showAddSheet.value = false;
  router.push({ name: "CaregiverScanMedicine" });
}

function startManual() {
  if (!isConnected.value) return;

  showAddSheet.value = false;
  router.push({ name: "CaregiverManualMedicine" });
}

function viewMedicine(med) {
  if (!isConnected.value) return;

  router.push({
    name: "CaregiverMedicineDetails",
    params: { id: med.id },
  });
}

/* ---------- Helpers ---------- */

function formatTime(time) {
  const [hour, minute] = String(time).split(":").map(Number);
  const period = hour >= 12 ? "PM" : "AM";

  return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${period}`;
}

function formatTimes(med) {
  const times = [...(med.times || med.scheduleTimes || [])]
    .filter((time) =>
      /^([01]\d|2[0-3]):[0-5]\d$/.test(String(time))
    )
    .sort();

  return times.map(formatTime).join(" · ") || "—";
}

function medicineDescription(med) {
  return [
    med.strength,
    med.quantity,
    med.meal_instruction,
  ]
    .filter(Boolean)
    .join(" · ");
}
</script>

<template>
  <section class="med-page">
    <h1>Medicines</h1>

    <p class="page-description">
      Manage medicines for your family member.
    </p>

    <FamilySelector />

    <template v-if="isConnected">
      <div class="list-head">
        <h2>{{ patientName }}'s Medicines</h2>

        <button
          class="add-btn"
          type="button"
          @click="showAddSheet = true"
        >
          + Add
        </button>
      </div>

      <p v-if="!meds.length" class="empty-message">
        No medicines yet for {{ patientName }}. Tap
        <strong>+ Add</strong> to scan a label or enter
        medicine information manually.
      </p>

      <div v-else class="med-list">
        <article
          v-for="med in meds"
          :key="med.id"
          class="med-card"
          role="button"
          tabindex="0"
          :aria-label="'View details for ' + med.name"
          @click="viewMedicine(med)"
          @keydown.enter="viewMedicine(med)"
          @keydown.space.prevent="viewMedicine(med)"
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
              <path
                d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z"
              />
              <path d="m8.5 8.5 7 7" />
            </svg>
          </div>

          <div class="med-details">
            <h3>{{ med.name }}</h3>

            <p
              v-if="medicineDescription(med)"
              class="med-line"
            >
              {{ medicineDescription(med) }}
            </p>

            <p class="med-time">
              {{ formatTimes(med) }}
            </p>
          </div>

          <svg
            class="chevron"
            width="22"
            height="22"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2.2"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="m9 6 6 6-6 6" />
          </svg>
        </article>
      </div>
    </template>

    <template v-else-if="selectedPatient?.status === 'pending'">
      <p class="empty-message">
        Waiting for {{ patientName }} to approve your
        connection request.
      </p>
    </template>

    <template v-else>
      <p class="empty-message">
        Select a connected family member above to see
        their medicines.
      </p>
    </template>
  </section>

  <!-- Add medicine bottom sheet -->

  <div
    v-if="showAddSheet && isConnected"
    class="sheet-overlay"
    @click.self="showAddSheet = false"
  >
    <div
      class="sheet"
      role="dialog"
      aria-modal="true"
      aria-label="Add medicine"
    >
      <h2>Add medicine</h2>

      <p>Adding medicine for {{ patientName }}.</p>

      <button
        class="sheet-primary"
        type="button"
        @click="startScan"
      >
        Scan label
      </button>

      <button
        class="sheet-secondary"
        type="button"
        @click="startManual"
      >
        Enter manually
      </button>

      <button
        class="sheet-cancel"
        type="button"
        @click="showAddSheet = false"
      >
        Cancel
      </button>
    </div>
  </div>
</template>

<style scoped>
.med-page {
  padding: 16px;
}

.med-page h1 {
  margin: 0 0 6px;
  font-size: 23px;
  font-weight: 600;
  color: var(--text);
}

.page-description {
  margin: 0 0 18px;
  font-size: 13px;
  color: var(--muted);
}

.list-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin: 18px 0 12px;
}

.list-head h2 {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  color: var(--text);
  overflow-wrap: anywhere;
}

.empty-message {
  margin: 18px 0;
  text-align: center;
  font-size: 13px;
  line-height: 1.6;
  color: var(--muted);
}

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
  cursor: pointer;
}

.med-card:hover {
  border-color: #b99bdc;
}

.med-card:focus-visible {
  outline: 3px solid var(--primary-dark);
  outline-offset: 2px;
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
  font-weight: 700;
  color: var(--text);
}

.med-line {
  margin: 3px 0 0;
  font-size: 12px;
  color: var(--muted);
  overflow-wrap: anywhere;
}

.med-time {
  margin: 3px 0 0;
  font-size: 12px;
  font-weight: 500;
  color: var(--primary-dark);
  overflow-wrap: anywhere;
}

.chevron {
  flex-shrink: 0;
  color: var(--muted);
}

/* ---------- Add medicine button ---------- */

.add-btn {
  border: 0;
  border-radius: 12px;
  padding: 10px 14px;
  min-height: 44px;
  background: var(--lavender);
  color: var(--primary-dark);
  font: inherit;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

/* ---------- Bottom sheet ---------- */

.sheet-overlay {
  position: absolute;
  inset: 0;
  z-index: 100;
  display: flex;
  align-items: flex-end;
  background: #0006;
  overflow: hidden;
}

.sheet {
  width: 100%;
  max-width: 100%;
  max-height: 85%;
  overflow-y: auto;
  padding: 22px 18px 26px;
  border-radius: 26px 26px 0 0;
  background: var(--background);
  box-sizing: border-box;
}

.sheet h2 {
  margin: 0 0 4px;
  font-size: 20px;
  color: var(--text);
}

.sheet p {
  margin: 0 0 14px;
  font-size: 13px;
  color: var(--muted);
}

.sheet button {
  width: 100%;
  min-height: 52px;
  margin-top: 8px;
  border: 0;
  border-radius: 16px;
  font: inherit;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
}

.sheet-primary {
  background: #8b5cc7;
  color: white;
}

.sheet-secondary {
  background: var(--lavender);
  color: var(--primary-dark);
}

.sheet-cancel {
  background: transparent;
  color: var(--muted);
}

button:focus-visible,
input:focus-visible,
select:focus-visible,
textarea:focus-visible {
  outline: 3px solid var(--primary-dark);
  outline-offset: 2px;
}
</style>
