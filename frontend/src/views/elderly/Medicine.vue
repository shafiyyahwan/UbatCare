<script setup>
import MedicineStock from "../../components/MedicineStock.vue";
import { ref, computed, watch } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useMedication } from "../../composables/useMedication";

const router = useRouter();
const route = useRoute();
const { meds } = useMedication();

/* ---------- Sort medicines ---------- */
const sortBy = ref("latest");
const sortOptions = [
  { value: "latest", label: "Newest" },
  { value: "oldest", label: "Oldest" },
  { value: "az", label: "A–Z" },
  { value: "za", label: "Z–A" },
];

function createdTime(med) {
  const value = med.createdAt;
  if (!value) return 0;
  if (typeof value.toMillis === "function") return value.toMillis();
  if (typeof value.seconds === "number") return value.seconds * 1000;
  return new Date(value).getTime() || 0;
}

const sortedMeds = computed(() => {
  const list = [...meds.value];
  const compareNames = (a, b) =>
    (a.name || "").localeCompare(b.name || "", undefined, {
      sensitivity: "base",
    });
  switch (sortBy.value) {
    case "az":
      return list.sort(compareNames);
    case "za":
      return list.sort((a, b) => compareNames(b, a));
    case "oldest":
      return list.sort((a, b) => createdTime(a) - createdTime(b) || compareNames(a, b));
    default:
      return list.sort((a, b) => createdTime(b) - createdTime(a) || compareNames(a, b));
  }
});

/* ---------- Add medicine (scan or manual) ---------- */
const showAddSheet = ref(false);

// Open the existing Add Medicine sheet when arriving from the Home banner.
// Remove the one-time query flag so refresh/back does not reopen the sheet.
watch(
  () => route.query.add,
  (add) => {
    if (add !== "true") return;
    showAddSheet.value = true;
    const { add: _add, ...query } = route.query;
    router.replace({ path: route.path, query, hash: route.hash });
  },
  { immediate: true }
);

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

    <div v-if="meds.length" class="sort-chips" role="group" aria-label="Sort medicines">
      <button
        v-for="option in sortOptions"
        :key="option.value"
        type="button"
        class="sort-chip"
        :class="{ active: sortBy === option.value }"
        :aria-pressed="sortBy === option.value"
        @click="sortBy = option.value"
      >
        {{ option.label }}
      </button>
    </div>

    <p v-if="!meds.length" class="empty-message">
      No medicines yet. Tap <strong>+ Add</strong> to add your first medicine.
    </p>

    <div v-else class="med-list">
      <div v-for="med in sortedMeds" :key="med.id" class="stock-card-group">
        <article
        class="med-card"
        role="button"
        tabindex="0"
        :aria-label="'View details for ' + med.name"
        @click="openDetails(med)"
        @keydown.enter="openDetails(med)"
        @keydown.space.prevent="openDetails(med)"
      >
        <div class="med-icon">
          <svg width="23" height="23" viewBox="0 0 24 24" fill="none"
            stroke="currentColor" stroke-width="2" stroke-linecap="round"
            stroke-linejoin="round">
            <path d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z" />
            <path d="m8.5 8.5 7 7" />
          </svg>
        </div>

        <div class="med-details">
          <h3>{{ med.name }} <MedicineStock :med="med" compact /></h3>
          <p v-if="med.purpose || med.frequency" class="med-line">
            {{ [med.purpose, med.frequency].filter(Boolean).join(" · ") }}
          </p>
        </div>

        <svg class="chevron" width="22" height="22" viewBox="0 0 24 24"
          fill="none" stroke="currentColor" stroke-width="2.2"
          stroke-linecap="round" stroke-linejoin="round">
          <path d="m9 6 6 6-6 6" />
        </svg>
      </article>
        </div>
    </div>
  </section>

  <!-- Add medicine bottom sheet -->
  <div v-if="showAddSheet" class="sheet-overlay" @click.self="showAddSheet = false">
    <div class="sheet" role="dialog" aria-label="Add medicine">
      <h2>Add medicine</h2>
      <p>Scanning the label is the fastest way.</p>
      <button class="sheet-primary" type="button" @click="startScan">Scan label</button>
      <button class="sheet-secondary" type="button" @click="startManual">Enter manually</button>
      <button class="sheet-cancel" type="button" @click="showAddSheet = false">Cancel</button>
    </div>
  </div>
</template>

<style scoped>
.stock-card-group { display:grid; gap:6px; min-width:0; }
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

/* ---------- Sort chips ---------- */
.sort-chips {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin: 4px 0 18px;
}

.sort-chip {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  padding: 8px 15px;
  border: 1px solid #ddd0ed;
  border-radius: 999px;
  background: white;
  color: var(--primary-dark);
  font: inherit;
  font-size: 12px;
  font-weight: 500;
  white-space: nowrap;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
}

.sort-chip.active {
  background: #8965b6;
  border-color: #8965b6;
  color: white;
  font-weight: 600;
}

.sort-chip:not(.active):hover {
  background: var(--lavender);
}

/* ---------- Medicine list ---------- */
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

@media (prefers-reduced-motion: reduce) {
  .sort-chip {
    transition: none;
  }
}
</style>
