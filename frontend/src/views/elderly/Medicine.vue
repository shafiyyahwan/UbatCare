<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useMedication } from "../../composables/useMedication";

const router = useRouter();

const { meds } = useMedication();

/* ---------- Add medicine (scan or manual) ---------- */

const showAddSheet = ref(false);

function startScan() {
  showAddSheet.value = false;
  router.push({ name: "ScanMedicine" });
}

function startManual() {
  showAddSheet.value = false;
  router.push({ name: "ManualMedicine" });
}

/* ---------- Open details ---------- */

function openDetails(med) {
  router.push({
    name: "MedicineDetails",
    params: { id: med.id },
  });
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

    <p v-if="!meds.length" class="empty-message">
      No medicines yet. Tap <strong>+ Add</strong> to scan your first one.
    </p>

    <div v-else class="med-list">
      <article
        v-for="med in meds"
        :key="med.id"
        class="med-card"
        role="button"
        tabindex="0"
        :aria-label="'View details for ' + med.name"
        @click="openDetails(med)"
        @keydown.enter="openDetails(med)"
        @keydown.space.prevent="openDetails(med)"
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

          <p v-if="med.strength || med.purpose" class="med-line">
            {{ [med.strength, med.purpose].filter(Boolean).join(" · ") }}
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
  </section>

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
      <button class="sheet-cancel" type="button" @click="showAddSheet = false">
        Cancel
      </button>
    </div>
  </div>
</template>

<style scoped>
.schedule {
  padding: 16px;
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
  font-size: 23px;
  font-weight: 600;
  color: var(--text);
}

.empty-message {
  margin: 24px 0;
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

.chevron {
  flex-shrink: 0;
  color: var(--muted);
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
