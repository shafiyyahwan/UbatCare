<script setup>
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useFamily } from "../../composables/useFamily";

const route = useRoute();
const router = useRouter();

const { meds, removeMedicine, loading, error } = useFamily();

/* ---------- Medicine lookup ---------- */

const med = computed(() =>
  meds.value.find((item) => String(item.id) === String(route.params.id)),
);

const missing = computed(() => !med.value);

/* ---------- Display helpers ---------- */

function formatTime(time) {
  const [hour, minute] = String(time).split(":").map(Number);
  const period = hour >= 12 ? "PM" : "AM";

  return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${period}`;
}

const scheduledTimes = computed(() =>
  [...(med.value?.times || [])]
    .filter((time) => /^([01]\d|2[0-3]):[0-5]\d$/.test(String(time)))
    .sort()
    .map((time) => formatTime(time)),
);

const quantityPerDose = computed(() => med.value?.quantity || "");

/* ---------- Remove flow ---------- */

const showConfirm = ref(false);
const removing = ref(false);

function askRemove() {
  showConfirm.value = true;
}

async function confirmRemove() {
  if (!med.value || removing.value) return;
  removing.value = true;
  try {
    await removeMedicine(med.value.id);
    showConfirm.value = false;
    await router.push({ name: "CaregiverMedicines" });
  } catch (err) {
    console.error(err);
    alert("Failed to remove medicine. Please try again.");
  } finally {
    removing.value = false;
  }
}

function cancelRemove() {
  if (!removing.value) showConfirm.value = false;
}

/* ---------- Navigation ---------- */

function goBack() {
  router.push({ name: "CaregiverMedicines" });
}

function editMedicine() {
  router.push({
    name: "CaregiverManualMedicine",
    query: { id: med.value.id },
  });
}
</script>

<template>
  <div class="details-page">
    <!-- Header -->
    <header class="details-top">
      <button class="back-btn" type="button" aria-label="Go back" @click="goBack">
        <svg
          width="22"
          height="22"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2.4"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path d="m15 18-6-6 6-6" />
        </svg>
      </button>

      <h1>Medicine Details</h1>
    </header>

    <main v-if="loading" class="details-body">
      <p role="status">Loading medicine...</p>
    </main>
    <main v-else-if="error" class="details-body">
      <p role="alert">Failed to load medicine.</p>
      <button class="btn-primary" type="button" @click="goBack">Back to My Medicines</button>
    </main>
    <main v-else-if="missing" class="details-body">
      <div class="section-card not-found">
        <h2>Medicine not found</h2>
        <p>
          This medicine is no longer available. It may have been removed or the
          link is invalid.
        </p>

        <button class="btn-primary" type="button" @click="goBack">
          Back to My Medicines
        </button>
      </div>
    </main>

    <main v-else class="details-body">
      <!-- Medication Details -->
      <section class="section-card">
        <h2>Medication Details</h2>

        <dl class="info-list">
          <div class="info-row">
            <dt>Medicine name</dt>
            <dd>{{ med.name }}</dd>
          </div>

          <div class="info-row">
            <dt>Purpose</dt>
            <dd :class="{ na: !med.purpose }">
              {{ med.purpose || "Not provided" }}
            </dd>
          </div>

          <div class="info-row">
            <dt>Strength</dt>
            <dd :class="{ na: !med.strength }">
              {{ med.strength || "Not provided" }}
            </dd>
          </div>

          <div class="info-row">
            <dt>Quantity per dose</dt>
            <dd :class="{ na: !quantityPerDose }">
              {{ quantityPerDose || "Not provided" }}
            </dd>
          </div>
        </dl>
      </section>

      <!-- Medication Schedule -->
      <section class="section-card">
        <h2>Medication Schedule</h2>

        <dl class="info-list">
          <div class="info-row">
            <dt>Frequency</dt>
            <dd :class="{ na: !med.frequency }">
              {{ med.frequency || "Not provided" }}
            </dd>
          </div>

          <div class="info-row">
            <dt>Scheduled dose times</dt>
            <dd :class="{ na: !scheduledTimes.length }">
              <template v-if="scheduledTimes.length">
                <span v-for="time in scheduledTimes" :key="time" class="time-chip">
                  {{ time }}
                </span>
              </template>
              <template v-else>Not provided</template>
            </dd>
          </div>

          <div class="info-row">
            <dt>Meal instructions</dt>
            <dd :class="{ na: !med.meal_instruction }">
              {{ med.meal_instruction || "Not provided" }}
            </dd>
          </div>
        </dl>
      </section>

      <!-- Additional Information -->
      <section class="section-card">
        <h2>Additional Information</h2>

        <dl class="info-list">
          <div class="info-row">
            <dt>Quantity supplied</dt>
            <dd :class="{ na: !med.more?.quantity_supplied }">
              {{ med.more?.quantity_supplied || "Not provided" }}
            </dd>
          </div>

          <div class="info-row">
            <dt>Manufacturer</dt>
            <dd :class="{ na: !med.manual?.manufacturer && !med.ocr?.manufacturer }">
              {{ med.manual?.manufacturer || med.ocr?.manufacturer || "Not provided" }}
            </dd>
          </div>

          <div class="info-row">
            <dt>Medicine source</dt>
            <dd :class="{ na: !med.more?.medicine_source }">
              {{ med.more?.medicine_source || "Not provided" }}
            </dd>
          </div>

          <div class="info-row">
            <dt>Expiry date</dt>
            <dd :class="{ na: !med.more?.expiry_date }">
              {{ med.more?.expiry_date || "Not provided" }}
            </dd>
          </div>

          <div class="info-row">
            <dt>Additional notes</dt>
            <dd :class="{ na: !med.additional_instructions && !med.more?.additional_notes }">
              {{ med.additional_instructions || med.more?.additional_notes || "Not provided" }}
            </dd>
          </div>
        </dl>
      </section>

      <!-- Actions -->
      <div class="actions">
        <button class="btn-primary" type="button" @click="editMedicine">
          Edit Medicine
        </button>

        <button class="btn-danger" type="button" @click="askRemove">
          Remove Medicine
        </button>
      </div>
    </main>

    <!-- Remove confirmation popup -->
    <div v-if="showConfirm" class="popup-overlay" @click.self="cancelRemove">
      <div class="popup" role="alertdialog" aria-label="Remove medicine">
        <h2>Remove medicine?</h2>
        <p>
          {{ med?.name }} will be removed from your medicines and schedule.
          This cannot be undone.
        </p>

        <button class="popup-delete" type="button" @click="confirmRemove" :disabled="removing">
          {{ removing ? "Removing..." : "Remove" }}
        </button>

        <button class="popup-cancel" type="button" @click="cancelRemove" :disabled="removing">
          Cancel
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.details-page {
  min-height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--background);
  color: var(--text);
}

/* Header */
.details-top {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 16px 6px;
  min-height: 56px;
}

.details-top h1 {
  margin: 0;
  font-size: 23px;
  font-weight: 600;
  color: var(--text);
}

.back-btn {
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  border: 0;
  border-radius: 12px;
  background: var(--lavender);
  color: var(--primary-dark);
  cursor: pointer;
}

/* Body */
.details-body {
  flex: 1;
  padding: 6px 16px 24px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.section-card {
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: white;
}

.section-card h2 {
  margin: 0 0 10px;
  font-size: 15px;
  font-weight: 700;
  color: var(--primary-dark);
}

.info-list {
  margin: 0;
}

.info-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  padding: 9px 0;
}

.info-row + .info-row {
  border-top: 1px solid var(--border);
}

.info-row dt {
  flex-shrink: 0;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--muted);
}

.info-row dd {
  margin: 0;
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text);
  overflow-wrap: anywhere;
  text-align: right;
}

.info-row dd.na {
  font-weight: 500;
  color: var(--muted);
}

.time-chip {
  display: inline-block;
  margin: 2px 0 2px 6px;
  padding: 4px 10px;
  border-radius: 9px;
  background: var(--lavender);
  color: var(--primary-dark);
  font-size: 12.5px;
}

/* Not found */
.not-found h2 {
  margin: 0 0 8px;
  font-size: 17px;
  color: var(--text);
}

.not-found p {
  margin: 0 0 4px;
  font-size: 13px;
  line-height: 1.6;
  color: var(--muted);
}

/* Actions */
.actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 4px;
}

.btn-primary,
.btn-danger {
  width: 100%;
  min-height: 52px;
  padding: 13px;
  border-radius: 16px;
  font: inherit;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
}

.btn-primary {
  border: 0;
  background: #8b5cc7;
  color: white;
}

.btn-danger {
  border: 2px solid #b3372a;
  background: transparent;
  color: #b3372a;
}

/* Remove confirmation popup */
.popup-overlay {
  position: fixed;
  inset: 0;
  z-index: 200;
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

button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

button:focus-visible {
  outline: 3px solid var(--primary-dark);
  outline-offset: 2px;
}
</style>
