<script setup>
import { reactive, ref, computed, watch, onMounted } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useMedication } from "../composables/useMedication";
import { useFamily } from "../composables/useFamily";
import { useScanDraft } from "../composables/useScanDraft";

const router = useRouter();
const route = useRoute();

const props = defineProps({ caregiver: Boolean });
const store = props.caregiver ? useFamily() : useMedication();
const { meds, addMedicine, updateMedicine, loading, error } = store;
const patientId = props.caregiver ? (store.selectedPatientId.value || '') : '';
const targetValid = computed(() => !props.caregiver || (!!patientId && store.selectedPatient.value?.id === patientId));
const { takeDraft } = useScanDraft();

const isEdit = computed(() => !!route.query.id);

const isScanned = computed(() => route.query.scan === "1" && !isEdit.value);

const editingMed = computed(() =>
  meds.value.find((med) => String(med.id) === String(route.query.id)),
);

const form = reactive({
  name: "",
  purpose: "",
  strength: "",
  amount: "",
  unit: "",
  noFixedQuantity: false,
  frequency: "",
  times: [],
  meal: "",
  quantity: "",
  manufacturer: "",
  source: "",
  expiry: "",
  notes: "",
});

const more = ref(false);

const units = [
  "Tablet(s)",
  "Capsule(s)",
  "mL",
  "mg",
  "Drop(s)",
  "Puff(s)",
  "Sachet(s)",
  "Other",
];

const meals = [
  "Before food",
  "After food",
  "With food",
  "With or without food",
  "Not stated",
];

/* ---------- Edit mode ---------- */
const initialized = ref(false);

watch(editingMed, (med) => {
  if (!isEdit.value || !med || initialized.value) return;
  initialized.value = true;
  const manual = med.manual || {};

  Object.assign(form, {
    name: med.name || "",
    purpose: med.purpose || "",
    strength: med.strength || "",
    amount: manual.amount ?? "",
    unit: manual.unit || "",
    noFixedQuantity: manual.noFixedQuantity === true,
    frequency: manual.frequency || med.times?.length || "",
    times: [...(manual.times || med.times || [])],
    meal: med.meal_instruction || "",
    quantity: med.more?.quantity_supplied || "",
    manufacturer: manual.manufacturer || med.ocr?.manufacturer || "",
    source: med.more?.medicine_source || "",
    expiry: med.more?.expiry_date || "",
    notes: med.additional_instructions || "",
  });
}, { immediate: true });

/* ---------- Load scanned medicine information ---------- */

onMounted(() => {
  if (!isScanned.value) return;

  const draft = takeDraft();

  if (!draft?.data) {
    console.warn("No scanned medicine data found.");
    return;
  }

  const data = draft.data;

  

  const frequencyMatch = String(data.frequency ?? "").match(/^\s*(\d+)\s*(?:times?\s*(?:\/|per|a)\s*day)?\s*$/i);
  const frequencyValue = frequencyMatch ? frequencyMatch[1] : "";

  Object.assign(form, {
    name: data.medication_name ?? "",
    purpose: data.purpose ?? "",
    strength: data.strength ?? "",
    amount: data.amount != null ? String(data.amount) : "",
    unit: data.unit ?? "",
    frequency: frequencyValue,
    times: Array.isArray(data.times)
      ? data.times.map((time) => String(time))
      : [],
    meal: meals.includes(data.meal_instruction) ? data.meal_instruction : "",
    quantity:
      data.quantity_supplied != null ? String(data.quantity_supplied) : "",
    manufacturer: data.manufacturer ?? "",
    source: data.medicine_source ?? "",
    expiry: data.expiry_date ?? "",
    notes: data.additional_instructions ?? "",
  });

  if (draft.photoUrl) URL.revokeObjectURL(draft.photoUrl);
});

/* ---------- Schedule ---------- */

const frequency = computed(() => {
  const n = Number(form.frequency);

  return Number.isInteger(n) && n >= 1 && n <= 24 ? n : 0;
});

watch(
  () => form.frequency,
  () => {
    const n = frequency.value;

    form.times = Array.from({ length: n }, (_, i) => form.times[i] || "");
  },
  { immediate: true },
);



watch(
  () => form.noFixedQuantity,
  (value) => {
    if (value) {
      form.amount = "";
      form.unit = "";
    }
  },
);

function preventNegative(event) {
  if (["-", "+", "e", "E"].includes(event.key)) {
    event.preventDefault();
  }
}

function positiveInput(key) {
  const value = form[key];

  if (value !== "" && Number(value) <= 0) {
    form[key] = "";
  }
}

const schedule = computed(() =>
  form.times.map((time) => ({
    time,
    dayOffset: 0,
  })),
);

function displayTime(time) {
  if (!time) return "";

  const [h, m] = time.split(":").map(Number);

  return `${h % 12 || 12}:${String(m).padStart(2, "0")} ${h >= 12 ? "PM" : "AM"}`;
}

/* ---------- Validation ---------- */

const dosageValid = computed(
  () =>
    form.noFixedQuantity ||
    (form.amount !== "" &&
      Number.isFinite(Number(form.amount)) &&
      Number(form.amount) > 0 &&
      !!form.unit),
);

const valid = computed(
  () =>
    !!form.name.trim() &&
    !!form.meal &&
    dosageValid.value &&
    frequency.value > 0 &&
    schedule.value.length === frequency.value &&
    schedule.value.every((dose) =>
      /^([01]\d|2[0-3]):[0-5]\d$/.test(dose.time),
    ) &&
    new Set(schedule.value.map((dose) => dose.time)).size === frequency.value,
);

function goBack() {
  router.push(props.caregiver ? { name: "CaregiverMedicines" } : "/elderly/medicine");
}

/* ---------- Save medicine ---------- */

const saving = ref(false);

async function save() {
  if (!valid.value || saving.value || !targetValid.value || loading.value || error.value) return;
  if (isEdit.value && !editingMed.value) return;

  const data = {
    ...form,
    frequency: frequency.value,
    times: [...form.times],
    schedule: schedule.value.map((dose) => ({ ...dose })),
    timezone: "Asia/Kuala_Lumpur",
    status: "confirmed",
    remindersEnabled: true,
  };

  const medicine = {
    ...(editingMed.value || {}),

    id: isEdit.value ? editingMed.value.id : Date.now(),

    name: form.name.trim(),
    dosage: [form.strength, form.amount, form.unit].filter(Boolean).join(" "),
    instructions: form.meal,
    scheduleTimes: [...form.times],
    strength: form.strength,
    purpose: form.purpose,

    quantity: form.noFixedQuantity
      ? "No fixed quantity"
      : [form.amount, form.unit].filter(Boolean).join(" "),

    meal_instruction: form.meal,
    additional_instructions: form.notes,

    frequency: `${frequency.value} times / day`,

    times: schedule.value.map((dose) => dose.time),
    schedule: data.schedule,

    more: {
      ...(editingMed.value?.more || {}),
      quantity_supplied: form.quantity,
      medicine_source: form.source,
      expiry_date: form.expiry,
      additional_notes: editingMed.value?.more?.additional_notes || "",
    },

    source: editingMed.value?.source || (isScanned.value ? "ocr" : "manual"),
    status: "confirmed",
    remindersEnabled: true,
    manual: data,
  };

  saving.value = true;

  try {
    if (isEdit.value) {
      await updateMedicine(medicine, patientId);
    } else {
      await addMedicine(medicine, patientId);
    }

    router.push(props.caregiver ? { name: "CaregiverMedicines" } : "/elderly/medicine");
  } catch (error) {
    console.error(error);
    alert("Failed to save medicine. Please try again.");
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <main class="medicine-page">
    <!-- Header -->

    <header class="page-header">
      <button type="button" class="back" aria-label="Go back" @click="goBack">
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

      <h1>
        {{ isEdit ? "Edit Medicine" : "Add Medicine" }}
      </h1>
    </header>

    <p v-if="!targetValid" class="hint">Select an approved family member first.</p>
    <p v-else-if="loading" class="hint">Loading medicines...</p>
    <p v-else-if="error" class="hint">Unable to load medicines.</p>
    <p v-else-if="isEdit && !editingMed" class="hint">
      Medicine not found. Please return to My Medicines.
    </p>

    <form v-else @submit.prevent="save">
      <!-- OCR Precaution Reminder -->

      <div v-if="isScanned" class="ocr-notice" role="alert">
        <div class="ocr-notice-title">
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path
              d="M10.3 3.9 2.4 17.5A2 2 0 0 0 4.1 20.5h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"
            />
            <path d="M12 9v4" />
            <path d="M12 17h.01" />
          </svg>

          <strong>Please review scanned information</strong>
        </div>

        <p>
          The information below was extracted from your medicine label using
          OCR. Some details may be missing or incorrect.
        </p>

        <p>
          Please verify all details against the original medicine label before
          saving. Check medication instructions with a pharmacist or healthcare
          professional if anything is unclear.
        </p>
      </div>

      <p class="hint"><span class="required">*</span> Required fields</p>

      <!-- Medication Details -->

      <h2>Medication Details</h2>

      <label>
        Medicine Name <span class="required">*</span>
        <input
          v-model.trim="form.name"
          required
          placeholder="Enter medicine name (e.g. Metformin)"
        />
      </label>

      <label>
        Purpose
        <input
          v-model="form.purpose"
          placeholder="Enter purpose (e.g. Diabetes)"
        />
      </label>

      <label>
        Strength
        <input
          v-model="form.strength"
          placeholder="Enter strength (e.g. 500 mg)"
        />
      </label>

      <div class="two">
        <label>
          Quantity per Dose
          <span v-if="!form.noFixedQuantity" class="required">*</span>
          <input
            v-model="form.amount"
            type="number"
            min="0.000001"
            step="any"
            placeholder="Enter quantity"
            :required="!form.noFixedQuantity"
            :disabled="form.noFixedQuantity"
            @keydown="preventNegative"
            @input="positiveInput('amount')"
          />
        </label>

        <label>
          Unit
          <span v-if="!form.noFixedQuantity" class="required">*</span>

          <select
            v-model="form.unit"
            :disabled="form.noFixedQuantity"
            :required="!form.noFixedQuantity"
          >
            <option value="" disabled>Select unit</option>

            <option v-for="unit in units" :key="unit" :value="unit">
              {{ unit }}
            </option>
          </select>
        </label>
      </div>

      <label class="quantity-checkbox">
        <input v-model="form.noFixedQuantity" type="checkbox" />
        <span>No fixed quantity</span>
      </label>

      <!-- Medication Schedule -->

      <h2>Medication Schedule</h2>

      <label>
        Frequency <span class="required">*</span>

        <div class="input-suffix">
          <input
            v-model="form.frequency"
            type="number"
            min="1"
            max="24"
            step="1"
            required
            placeholder="Enter frequency"
            @keydown="preventNegative"
            @input="positiveInput('frequency')"
          />
          <span>times / day</span>
        </div>
      </label>

      <label v-for="(_, i) in form.times" :key="i">
        Dose {{ i + 1 }} Time
        <span class="required">*</span>

        <input v-model="form.times[i]" type="time" required />
      </label>

      <!-- Meal Instructions -->

      <label>
        Meal Instructions
        <span class="required">*</span>

        <select v-model="form.meal" required>
          <option value="" disabled>Select meal instructions</option>

          <option v-for="meal in meals" :key="meal" :value="meal">
            {{ meal }}
          </option>
        </select>
      </label>

      <!-- More Information -->

      <button
        type="button"
        class="accordion"
        :aria-expanded="more"
        @click="more = !more"
      >
        More Information

        <svg
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          :class="{ rotated: more }"
        >
          <path d="m6 9 6 6 6-6" />
        </svg>
      </button>

      <section v-if="more">
        <label>
          Quantity Supplied

          <input
            v-model="form.quantity"
            type="number"
            min="0"
            step="any"
            placeholder="Enter quantity"
            @keydown="preventNegative"
          />
        </label>

        <label>
          Manufacturer

          <input
            v-model="form.manufacturer"
            placeholder="Enter manufacturer name"
          />
        </label>

        <label>
          Medicine Source

          <input v-model="form.source" placeholder="e.g. Clinic or pharmacy" />
        </label>

        <label>
          Expiry Date

          <input v-model="form.expiry" type="date" />
        </label>

        <label>
          Additional Notes

          <textarea
            v-model="form.notes"
            rows="4"
            placeholder="Anything else to remember"
          ></textarea>
        </label>
      </section>

      <!-- Save Button -->

      <button
        class="primary save-btn"
        type="submit"
        :disabled="!valid || saving"
      >
        {{ saving ? "Saving..." : isEdit ? "Save Changes" : "Save Medicine" }}
      </button>
    </form>
  </main>
</template>

<style scoped>
* {
  box-sizing: border-box;
}

.medicine-page {
  width: 100%;
  max-width: 100%;
  min-height: 100%;
  margin: 0;
  padding: 16px 16px 28px;
  background: var(--background, #f5f1fc);
  color: var(--text, #30283e);
  font-family: Poppins, sans-serif;
}

/* Header */

.page-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 18px;
}

input[type="time"],
input[type="date"] {
  display: block;
  width: 100%;
  min-width: 0;
  max-width: 100%;
  box-sizing: border-box;
  -webkit-appearance: none;
  appearance: none;
}

input[type="time"]::-webkit-date-and-time-value,
input[type="date"]::-webkit-date-and-time-value {
  text-align: left;
  min-width: 0;
}

h1 {
  font-size: 23px;
  font-weight: 600;
  margin: 0;
  color: var(--text, #30283e);
}

h2 {
  font-size: 17px;
  font-weight: 600;
  margin: 24px 0 12px;
}

h3 {
  font-size: 16px;
  font-weight: 600;
  margin: 0 0 12px;
}

.back {
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  border: 0;
  border-radius: 12px;
  background: var(--lavender);
  color: var(--primary-dark, #7045a0);
  cursor: pointer;
}

/* Form */

label {
  display: block;
  font-size: 13px;
  font-weight: 600;
  margin: 14px 0;
  color: var(--text, #554c63);
}

input,
select,
textarea {
  display: block;
  width: 100%;
  min-width: 0;
  min-height: 48px;
  margin-top: 7px;
  padding: 12px;
  border: 1px solid var(--border, #d9d2e3);
  border-radius: 12px;
  background: white;
  color: var(--text, #30283e);
  font: inherit;
  font-size: 13px;
  font-weight: 400;
}

input::placeholder,
textarea::placeholder {
  color: #a39aaa;
}

input:disabled,
select:disabled,
input:read-only {
  background: #eeeaf3;
}

textarea {
  resize: vertical;
}

input[type="number"] {
  appearance: textfield;
  -moz-appearance: textfield;
}

input::-webkit-inner-spin-button,
input::-webkit-outer-spin-button {
  -webkit-appearance: none;
  margin: 0;
}

.two {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.two > * {
  min-width: 0;
}

.required {
  color: #b33745;
}

.hint {
  font-size: 12px;
  line-height: 1.6;
  color: var(--muted, #82778f);
}

.field-label {
  margin-bottom: 8px;
}

/* OCR Precaution Reminder */

.ocr-notice {
  padding: 14px;
  margin-bottom: 18px;
  border: 1px solid #e8c77e;
  border-radius: 14px;
  background: #fff8e8;
  color: #72521c;
}

.ocr-notice-title {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-bottom: 8px;
  font-size: 14px;
}

.ocr-notice-title svg {
  flex-shrink: 0;
  color: #b7791f;
}

.ocr-notice p {
  margin: 6px 0 0;
  font-size: 12px;
  line-height: 1.6;
  color: #72521c;
}

/* Buttons */

button {
  font: inherit;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  min-height: 46px;
  border: 0;
  border-radius: 12px;
}

button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

button:focus-visible,
input:focus-visible,
select:focus-visible,
textarea:focus-visible {
  outline: 2px solid #8965b6;
  outline-offset: 2px;
}

.primary {
  width: 100%;
  padding: 13px;
  background: #8965b6;
  color: white;
}

.save-btn {
  margin-top: 24px;
  min-height: 50px;
}

/* Number Input */

.input-suffix {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 7px;
}

.input-suffix input {
  flex: 1;
  min-width: 0;
  margin: 0;
}

.input-suffix span {
  flex-shrink: 0;
  font-size: 12px;
  font-weight: 500;
  color: var(--muted, #82778f);
}

/* Schedule Preview */

.preview {
  margin-top: 16px;
  padding: 14px;
  border: 1px solid var(--border, #ddd2ea);
  border-radius: 14px;
  background: white;
}

.preview-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
  font-size: 12px;
}

.preview-row span {
  color: var(--muted, #82778f);
}

.preview-row strong {
  text-align: right;
  font-weight: 600;
}

.preview small {
  font-size: 10px;
  font-weight: 400;
}

/* More Information */

.accordion {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 13px 14px;
  margin-top: 20px;
  background: #e9dff5;
  color: #643b91;
}

.accordion svg {
  transition: transform 0.2s ease;
}

.rotated {
  transform: rotate(180deg);
}

/* Confirmation Popup */

.popup-overlay {
  position: absolute;
  inset: 0;
  z-index: 150;
  display: grid;
  place-items: center;
  padding: 20px;
  background: #0006;
  font-family: Poppins, sans-serif;
}

.popup {
  width: 100%;
  max-width: 340px;
  max-height: 85%;
  overflow-y: auto;
  padding: 20px;
  border-radius: 20px;
  background: white;
  color: var(--text, #30283e);
}

.popup h3 {
  font-size: 19px;
  margin-bottom: 8px;
}

.popup p {
  font-size: 13px;
  line-height: 1.6;
  color: #776b85;
}

.confirmation-details {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 14px;
  margin: 16px 0;
  border-radius: 12px;
  background: #f5f1fc;
  font-size: 13px;
}

.confirmation-details strong {
  font-size: 15px;
}

.confirmation-times {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 6px;
}

.confirmation-times span {
  padding: 5px 9px;
  border-radius: 8px;
  background: #e9dff5;
  color: #643b91;
  font-size: 11px;
}

.cancel-btn {
  width: 100%;
  margin-top: 10px;
  background: #e9dff5;
  color: #643b91;
}
 .quantity-checkbox {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: -5px 0 14px;
  font-size: 12px;
  font-weight: 400;
  cursor: pointer;
}

.quantity-checkbox input {
  width: 16px;
  height: 16px;
  min-height: 16px;
  margin: 0;
  padding: 0;
  accent-color: #8965b6;
  cursor: pointer;
}
</style>
