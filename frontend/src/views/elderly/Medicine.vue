<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
const router = useRouter();
import { useMedication } from "../../composables/useMedication";
import ScanMedicine from "./ScanMedicine.vue";
import ManualMedicine from "./ManualMedicine.vue";


const { meds, addMedicine, updateMedicine, removeMedicine } = useMedication();

/* ---------- Add medicine (scan or manual) ---------- */

const showAddSheet = ref(false);
const showScan = ref(false);
const showManual = ref(false);
const showAddPage = ref(false);

// Medicine currently being edited (null when adding)
const editingMed = ref(null);
const pendingEdit = ref(null);

function startScan() {
  showAddSheet.value = false;
  router.push("/elderly/scan-medicine");
}

function startManual() {
  showAddSheet.value = false;
  router.push("/elderly/manual-medicine");
}

// Called after the user confirms the AddMedicine page
function handleAddPageSaved(data) {
  showAddPage.value = false;
  addPageInitial.value = null;

  if (data.status === "draft") {
    // Drafts are stored but do not activate reminders.
    addMedicine({
      id: Date.now(),
      name: data.name,
      strength: data.strength || "",
      purpose: data.purpose || "",
      quantity: [data.amount, data.unit].filter(Boolean).join(" ") || "",
      meal_instruction: data.meal || "",
      additional_instructions: data.notes || "",
      frequency: data.status === "confirmed" ? `${data.frequency} times / day` : "",
      times: [],
      schedule: data.schedule, // generated times, inactive for drafts
      more: {
        quantity_supplied: data.quantity || "",
        medicine_source: data.source || "",
        expiry_date: data.expiry || "",
        additional_notes: "",
      },
      source: "manual",
      status: "draft",
      manual: data, // full AddMedicine payload, ready for Firebase later
    });
    // TODO: save `data` to Firebase using your teammates' saving function
    return;
  }

  addMedicine({
    id: Date.now(),
    name: data.name,
    strength: data.strength || "",
    purpose: data.purpose || "",
    quantity: [data.amount, data.unit].filter(Boolean).join(" ") || "",
    meal_instruction: data.meal || "",
    additional_instructions: data.notes || "",
    frequency: `${data.frequency} times / day`,
    times: data.schedule.map((dose) => dose.time),
    more: {
      quantity_supplied: data.quantity || "",
      medicine_source: data.source || "",
      expiry_date: data.expiry || "",
      additional_notes: "",
    },
    source: "manual",
    status: "confirmed",
    manual: data, // full AddMedicine payload, ready for Firebase later
  });
  // TODO: save `data` to Firebase using your teammates' saving function
}

// "Scan Medication Label" inside AddMedicine opens the OCR flow;
// extracted details are handed back into the AddMedicine form.
const addPageInitial = ref(null);

function startScanFromAddPage() {
  showScan.value = true;
}

// Called after the user confirms the reviewed OCR details.
// When the AddMedicine page is open, extraction pre-fills its form;
// otherwise a new medicine is added directly (existing bottom-sheet flow).
function handleScanSaved(data) {
  showScan.value = false;

  if (showAddPage.value) {
    // Only fields actually extracted from the label are passed on;
    // dosage and scheduling are never guessed.
    addPageInitial.value = {
      medication_name: data.medication_name || "",
      strength: data.strength || "",
      quantity: data.quantity || "",
      dosage_instruction: data.dosage_instruction || "",
      manufacturer: data.manufacturer || "",
      expiry_date: data.expiry_date || "",
      additional_instructions: data.additional_instructions || "",
      ocr: data, // full OCR payload, ready for Firebase later
    };
    // TODO: save `data` to Firebase using your teammates' saving function
    return;
  }

  addMedicine({
    id: Date.now(),
    name: data.medication_name,
    strength: data.strength || "",
    purpose: "",
    quantity: "",
    meal_instruction: "",
    additional_instructions: data.additional_instructions || "",
    dosage_instruction: data.dosage_instruction || "",
    frequency: null,
    times: [data.time],
    more: {
      quantity_supplied: data.quantity || "",
      medicine_source: data.manufacturer || "",
      expiry_date: data.expiry_date || "",
      additional_notes: "",
    },
    source: "ocr",
    ocr: data, // all seven reviewed fields, ready for Firebase later
  });
  // TODO: save `data` to Firebase using your teammates' saving function
}

/* ---------- Manual edit flow ---------- */

// Called after the user saves the ManualMedicine edit form
function handleManualSaved(data) {
  if (!editingMed.value) return;

  pendingEdit.value = {
    ...editingMed.value,
    name: data.medication_name,
    strength: data.strength || "",
    purpose: data.purpose || "",
    quantity: data.quantity || "",
    meal_instruction: data.meal_instruction || "",
    dosage_instruction: data.dosage_instruction || "",
    additional_instructions: data.additional_instructions || "",
    frequency: data.frequency,
    times: data.times,
    more: {
      quantity_supplied: data.quantity_supplied || "",
      medicine_source: data.medicine_source || "",
      expiry_date: data.expiry_date || "",
      additional_notes: data.additional_notes || "",
    },
    manual: data, // all manual-entry fields, ready for Firebase later
  };
  // TODO: save `data` to Firebase using your teammates' saving function
}

function confirmEdit() {
  if (!pendingEdit.value) return;
  updateMedicine(pendingEdit.value);
  pendingEdit.value = null;
  editingMed.value = null;
  showManual.value = false;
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
    query: { id: med.id }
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
  return [...(med.times || [])].filter(time => typeof time === "string" && /^([01]\d|2[0-3]):[0-5]\d$/.test(time))
    .sort()
    .map((time) => formatTime(time))
    .join(" · ") || "—";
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

    <p v-if="!meds.length" class="empty-message">No medicines added yet</p>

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
            <path
              d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z"
            />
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
            <svg
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="currentColor"
            >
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
  <div
    v-if="menuMedId !== null"
    class="menu-backdrop"
    @click="closeMenu"
  ></div>

  <!-- Delete confirmation popup -->
  <div
    v-if="deleteMed"
    class="popup-overlay"
    @click.self="deleteMed = null"
  >
    <div
      class="popup"
      role="alertdialog"
      aria-label="Delete medicine"
    >
      <h2>Delete medicine?</h2>
      <p>
        {{
          deleteMed.name
        }} will be removed from your medicines and schedule.
      </p>

      <button
        class="popup-delete"
        type="button"
        @click="confirmDelete"
      >
        Delete
      </button>

      <button
        class="popup-cancel"
        type="button"
        @click="deleteMed = null"
      >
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
    @close="showScan = false"
    @saved="handleScanSaved"
  />

  <ManualMedicine
    v-if="showManual"
    :initial="editingMed"
    @close="
      showManual = false;
      editingMed = null;
    "
    @saved="handleManualSaved"
  />
  <div v-if="pendingEdit" class="popup-overlay edit-confirm" @click.self="pendingEdit = null">
    <div class="popup" role="alertdialog" aria-label="Confirm changes">
      <h2>Confirm changes?</h2>
      <p>Please confirm that the updated details and reminder times match your prescription.</p>
      <button class="sheet-primary" type="button" @click="confirmEdit">Confirm</button>
      <button class="popup-cancel" type="button" @click="pendingEdit = null">Cancel</button>
    </div>
  </div>
</template>

<style scoped>
.schedule { padding: 16px; }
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
.edit-confirm.popup-overlay { z-index: 150; }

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
