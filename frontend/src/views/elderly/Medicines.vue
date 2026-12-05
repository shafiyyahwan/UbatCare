<script setup>
import { ref } from "vue";
import ScanMedicine from "./ScanMedicine.vue";

defineProps({
  meds: { type: Array, required: true },
});

// Sent up to Dashboard.vue, which owns the medication list
const emit = defineEmits(["medicine-saved"]);

/* ---------- Add medicine (scan or manual) ---------- */

const showAddSheet = ref(false);
const showScan = ref(false);
const scanManual = ref(false);

function startScan() {
  showAddSheet.value = false;
  scanManual.value = false;
  showScan.value = true;
}

function startManual() {
  showAddSheet.value = false;
  scanManual.value = true;
  showScan.value = true;
}

function handleSaved(data) {
  showScan.value = false;
  emit("medicine-saved", data);
}

/* ---------- Helpers ---------- */

function formatTime(time) {
  const [hour, minute] = time.split(":").map(Number);
  const period = hour >= 12 ? "PM" : "AM";

  return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${period}`;
}
</script>

<template>
  <section class="schedule">
    <div class="section-head">
      <h2>My Medicines</h2>

      <button class="add-btn" type="button" @click="showAddSheet = true">
        + Add
      </button>
    </div>

    <div class="med-list">
      <article v-for="med in meds" :key="med.id" class="med-card">
        <div class="med-icon" :class="{ 'med-icon-taken': med.taken }">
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
            <template v-if="med.taken">
              <circle cx="12" cy="12" r="9" />
              <path d="m8 12 3 3 5-6" />
            </template>

            <template v-else>
              <path d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z" />
              <path d="m8.5 8.5 7 7" />
            </template>
          </svg>
        </div>

        <div class="med-details">
          <h3>{{ med.name }}</h3>
          <p>{{ med.dosage }}</p>
          <p class="med-time">
            {{ formatTime(med.time) }}
          </p>
        </div>

        <span
          class="status"
          :class="med.taken ? 'status-taken' : 'status-pending'"
        >
          {{ med.taken ? "Taken" : "Pending" }}
        </span>
      </article>
    </div>

    <!-- Add medicine bottom sheet -->
    <div
      v-if="showAddSheet"
      class="sheet-overlay"
      @click.self="showAddSheet = false"
    >
      <div class="sheet" role="dialog" aria-label="Add medicine">
        <h2>Add medicine</h2>
        <p>Scanning the label is the fastest way.</p>
        <button class="sheet-primary" type="button" @click="startScan">
          Scan label
        </button>
        <button class="sheet-secondary" type="button" @click="startManual">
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

    <ScanMedicine
      v-if="showScan"
      :manual="scanManual"
      @close="showScan = false"
      @saved="handleSaved"
    />
  </section>
</template>

<style scoped>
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

.med-icon-taken {
  background: #e5f6e9;
  color: #258647;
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

/* ---------- Add medicine button and bottom sheet ---------- */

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

/* Positioned against .dashboard (position: relative), so the sheet
   covers the whole phone screen including the bottom navigation. */
.sheet-overlay {
  position: absolute;
  inset: 0;
  z-index: 100;
  display: flex;
  align-items: flex-end;
  background: #0006;
}

.sheet {
  width: 100%;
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

button:focus-visible {
  outline: 3px solid var(--primary-dark);
  outline-offset: 3px;
}
</style>