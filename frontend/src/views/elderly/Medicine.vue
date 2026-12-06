<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useMedication } from "../../composables/useMedication";

const router = useRouter();

const { meds, addMedicine, removeMedicine } = useMedication();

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

/* ---------- Card details and three-dot menu ---------- */

const expandedId = ref(null);
const menuMedId = ref(null);
const deleteMed = ref(null);

function toggleDetails(id) {
  expandedId.value = expandedId.value === id ? null : id;
}

function toggleMenu(id) {
  menuMedId.value = menuMedId.value === id ? null : id;
}

function closeMenu() {
  menuMedId.value = null;
}

function startEdit(med) {
  closeMenu();

  router.push({
    name: "ManualMedicine",
    query: { id: med.id },
  });
}

function askDelete(med) {
  closeMenu();
  deleteMed.value = med;
}

function confirmDelete() {
  if (deleteMed.value) {
    removeMedicine(deleteMed.value.id);
    deleteMed.value = null;
  }
}

function frequencyLabel(med) {
  if (med.frequency) return med.frequency;

  return "Not confirmed";
}

/* ---------- Helpers ---------- */

function formatTime(time) {
  const [hour, minute] = time.split(":").map(Number);
  const period = hour >= 12 ? "PM" : "AM";

  return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${period}`;
}

function formatTimes(med) {
  return (
    [...(med.times || [])]
      .filter(
        (time) =>
          typeof time === "string" && /^([01]\d|2[0-3]):[0-5]\d$/.test(time),
      )
      .sort()
      .map((time) => formatTime(time))
      .join(" · ") || "—"
  );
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
      <article v-for="med in meds" :key="med.id" class="med-card">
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

        <div class="menu-wrap">
          <button
            class="dots-btn"
            type="button"
            aria-label="Medicine options"
            :aria-expanded="menuMedId === med.id"
            @click="toggleMenu(med.id)"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
              <circle cx="12" cy="5" r="1.8" />
              <circle cx="12" cy="12" r="1.8" />
              <circle cx="12" cy="19" r="1.8" />
            </svg>
          </button>

          <div v-if="menuMedId === med.id" class="menu" role="menu">
            <button
              class="menu-item"
              type="button"
              role="menuitem"
              @click="startEdit(med)"
            >
              Edit
            </button>

            <button
              class="menu-item menu-danger"
              type="button"
              role="menuitem"
              @click="askDelete(med)"
            >
              Delete
            </button>
          </div>
        </div>

        <div class="card-bottom">
          <div v-if="expandedId === med.id" class="med-extra">
            <div class="extra-row">
              <span class="extra-label">Frequency</span>
              <span class="extra-value">{{ frequencyLabel(med) }}</span>
            </div>

            <div class="extra-row">
              <span class="extra-label">Meal instructions</span>
              <span class="extra-value">{{ med.meal_instruction || "—" }}</span>
            </div>

            <div class="extra-row">
              <span class="extra-label">Scheduled times</span>
              <span class="extra-value">{{ formatTimes(med) }}</span>
            </div>
          </div>

          <button
            class="details-toggle"
            type="button"
            :aria-expanded="expandedId === med.id"
            @click="toggleDetails(med.id)"
          >
            {{ expandedId === med.id ? "Hide details" : "View details" }}
            <svg
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              :class="{ rotated: expandedId === med.id }"
            >
              <path d="m6 9 6 6 6-6" />
            </svg>
          </button>
        </div>
      </article>
    </div>
  </section>

  <!-- Blocks clicks outside the open three-dot menu -->
  <div v-if="menuMedId !== null" class="menu-backdrop" @click="closeMenu"></div>

  <!-- Delete confirmation popup -->
  <div v-if="deleteMed" class="popup-overlay" @click.self="deleteMed = null">
    <div class="popup" role="alertdialog" aria-label="Delete medicine">
      <h2>Delete medicine?</h2>
      <p>{{ deleteMed.name }} will be removed from your medicines and schedule.</p>

      <button class="popup-delete" type="button" @click="confirmDelete">
        Delete
      </button>

      <button class="popup-cancel" type="button" @click="deleteMed = null">
        Cancel
      </button>
    </div>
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
  position: relative;
  display: grid;
  grid-template-columns: 43px minmax(0, 1fr) 36px;
  align-items: start;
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
  font-weight: 700;
  color: var(--text);
}

.med-line {
  margin: 3px 0 0;
  font-size: 12px;
  color: var(--muted);
  overflow-wrap: anywhere;
}

.card-bottom {
  grid-column: 1 / -1;
  min-width: 0;
}

.details-toggle {
  width: 100%;
  justify-content: center;
  min-height: 36px;
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 6px;
  padding: 4px 0;
  border: 0;
  background: transparent;
  color: var(--primary-dark);
  font: inherit;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}

.details-toggle svg {
  flex-shrink: 0;
  transition: transform 0.2s ease;
}

.details-toggle .rotated {
  transform: rotate(180deg);
}

.med-extra {
  margin-top: 4px;
  padding: 10px 12px;
  border-radius: 12px;
  background: var(--background);
}

.extra-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.extra-row + .extra-row {
  margin-top: 8px;
}

.extra-label {
  flex-shrink: 0;
  font-size: 12px;
  font-weight: 600;
  color: var(--muted);
}

.extra-value {
  font-size: 12px;
  font-weight: 500;
  color: var(--text);
  overflow-wrap: anywhere;
  text-align: right;
}

/* Three-dot menu */
.menu-wrap {
  position: relative;
  flex-shrink: 0;
}

.dots-btn {
  width: 36px;
  height: 36px;
  display: grid;
  place-items: center;
  border: 0;
  border-radius: 10px;
  background: transparent;
  color: var(--muted);
  cursor: pointer;
}

.dots-btn:hover {
  background: var(--lavender);
  color: var(--primary-dark);
}

.menu {
  position: absolute;
  top: 40px;
  right: 0;
  z-index: 92;
  min-width: 130px;
  padding: 6px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: white;
  box-shadow: 0 6px 18px rgba(112, 66, 173, 0.18);
}

.menu-item {
  display: block;
  width: 100%;
  padding: 11px 12px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--text);
  font: inherit;
  font-size: 13px;
  font-weight: 600;
  text-align: left;
  cursor: pointer;
}

.menu-item:hover {
  background: var(--lavender);
  color: var(--primary-dark);
}

.menu-danger {
  color: #b3372a;
}

.menu-danger:hover {
  background: #fbe4e1;
  color: #b3372a;
}

/* Transparent layer that closes the menu on outside taps */
.menu-backdrop {
  position: absolute;
  inset: 0;
  z-index: 91;
  background: transparent;
}

/* Delete confirmation popup */
.popup-overlay {
  position: absolute;
  inset: 0;
  z-index: 100;
  display: grid;
  place-items: center;
  padding: 20px;
  background: #0006;
}

.popup {
  width: min(340px, 100%);
  padding: 20px;
  border-radius: 20px;
  background: white;
  box-sizing: border-box;
  color: var(--text);
}

.popup h2 {
  margin: 0 0 8px;
  font-size: 19px;
}

.popup p {
  margin: 0 0 6px;
  font-size: 13px;
  line-height: 1.5;
  color: var(--muted);
  overflow-wrap: anywhere;
}

.popup button {
  width: 100%;
  min-height: 50px;
  margin-top: 10px;
  border: 0;
  border-radius: 14px;
  font: inherit;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
}

.popup-delete {
  background: #b3372a;
  color: white;
}

.popup-cancel {
  background: var(--lavender);
  color: var(--primary-dark);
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
  .details-toggle svg {
    transition: none !important;
  }
}
</style>