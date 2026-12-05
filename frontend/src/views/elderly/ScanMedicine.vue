<script setup>
import { computed, reactive, ref, onUnmounted } from "vue";
import { useRouter } from "vue-router";
import { useMedication } from "../../composables/useMedication";

const router = useRouter();
const { addMedicine } = useMedication();

/* ---------- Props and Events ---------- */

const props = defineProps({
  // true when the user chooses "Enter manually"
  manual: { type: Boolean, default: false },
});

const emit = defineEmits(["close", "saved"]);

/* ---------- Configuration ---------- */

const API_BASE_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:5000"
).replace(/\/+$/, "");

const API_URL = `${API_BASE_URL}/api/ocr`;

const MAX_SIZE = 10 * 1024 * 1024; // 10 MB
const SCAN_TIMEOUT_MS = 60000; // stop waiting after 60 seconds

const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"];

/* ---------- Field Definitions ---------- */

const fieldDefs = [
  {
    key: "medication_name",
    label: "Medicine name",
    type: "input",
    required: true,
  },
  {
    key: "strength",
    label: "Strength",
    type: "input",
  },
  {
    key: "quantity",
    label: "Quantity",
    type: "input",
  },
  {
    key: "manufacturer",
    label: "Manufacturer",
    type: "input",
  },
  {
    key: "expiry_date",
    label: "Expiry date",
    type: "input",
    hint: "e.g. 2027-05-30",
  },
  {
    key: "dosage_instruction",
    label: "Dosage instruction",
    type: "textarea",
  },
  {
    key: "additional_instructions",
    label: "Additional instructions",
    type: "textarea",
  },
];

/* ---------- State ---------- */

// capture | processing | error | review | confirm

const step = ref(props.manual ? "review" : "capture");

const file = ref(null);
const previewUrl = ref("");

const fileError = ref("");
const errorMessage = ref("");

const showZoom = ref(false);
const agree = ref(false);
const takeTime = ref("08:00");

const cameraInput = ref(null);
const galleryInput = ref(null);

let controller = null;

const fields = reactive(
  Object.fromEntries(fieldDefs.map(({ key }) => [key, ""])),
);

/* ---------- Computed Properties ---------- */

const isScanning = computed(() => step.value === "processing");

const canContinue = computed(() => fields.medication_name.trim().length > 0);

const canSave = computed(() => agree.value && !!takeTime.value);

/* ---------- Field Helpers ---------- */

function isMissing(key) {
  return !String(fields[key] ?? "").trim();
}

function getFieldValue(key) {
  const value = fields[key];

  return String(value ?? "").trim() || null;
}

/* ---------- Image Management ---------- */

function clearImage() {
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value);
  }

  previewUrl.value = "";
  file.value = null;
}

function onFileChosen(event) {
  const chosen = event.target.files?.[0];

  // Allow selecting the same image again.
  event.target.value = "";

  if (!chosen) return;

  fileError.value = "";

  if (!ALLOWED_TYPES.includes(chosen.type)) {
    fileError.value = "Please choose a JPG, PNG or WEBP photo.";
    return;
  }

  if (chosen.size > MAX_SIZE) {
    fileError.value =
      "This photo is larger than 10 MB. Please choose a smaller one.";
    return;
  }

  // Only replace the current photo once the new one is valid.
  clearImage();
  file.value = chosen;
  previewUrl.value = URL.createObjectURL(chosen);
}

/* ---------- OCR Processing ---------- */

async function scan() {
  if (!file.value || isScanning.value) return;

  step.value = "processing";
  errorMessage.value = "";

  const requestController = new AbortController();
  controller = requestController;

  // Abort and show an error if the backend takes too long.
  let timedOut = false;
  const timeoutId = setTimeout(() => {
    timedOut = true;
    requestController.abort();
  }, SCAN_TIMEOUT_MS);

  const formData = new FormData();

  // Flask expects the uploaded image under the field name "image".
  // Do not set Content-Type: the browser adds the multipart boundary itself.
  formData.append("image", file.value);

  try {
    const response = await fetch(API_URL, {
      method: "POST",
      body: formData,
      signal: requestController.signal,
    });

    let result = null;

    try {
      result = await response.json();
    } catch {
      result = null;
    }

    // Validate the response before accessing extracted information.
    const validData =
      result?.data &&
      typeof result.data === "object" &&
      !Array.isArray(result.data);

    if (response.ok && result?.success === true && validData) {
      fieldDefs.forEach(({ key }) => {
        fields[key] = result.data[key] ?? "";
      });

      step.value = "review";
    } else {
      errorMessage.value =
        result?.message || "The label could not be read. Please try again.";

      step.value = "error";
    }
  } catch (error) {
    // The user pressed Cancel: cancelScan() already changed the step.
    if (error.name === "AbortError" && !timedOut) {
      return;
    }

    errorMessage.value = timedOut
      ? "Scanning is taking too long. Please try again."
      : "Cannot reach the scanning service. Check your connection and try again.";

    step.value = "error";
  } finally {
    clearTimeout(timeoutId);

    // Only clear the controller belonging to this request.
    if (controller === requestController) {
      controller = null;
    }
  }
}

function cancelScan() {
  controller?.abort();
  controller = null;

  step.value = "capture";
}

/* ---------- Navigation ---------- */

function rescan() {
  clearImage();

  fileError.value = "";
  errorMessage.value = "";
  showZoom.value = false;

  step.value = "capture";
}

function goManual() {
  fieldDefs.forEach(({ key }) => {
    fields[key] = "";
  });

  clearImage();

  fileError.value = "";
  errorMessage.value = "";

  step.value = "review";
}

function toConfirm() {
  if (!canContinue.value) return;

  agree.value = false;
  step.value = "confirm";
}

function back() {
  if (step.value === "confirm") {
    step.value = "review";
  } else if (step.value === "review" && previewUrl.value) {
    // Return to the photo screen without losing the photo.
    step.value = "capture";
  } else {
    router.push("/elderly/medicine");
  }
}

/* ---------- Save Medicine ---------- */

function save() {
  if (!canSave.value) return;

  addMedicine({
    id: Date.now(),
    name: fields.medication_name.trim(),
    strength: fields.strength || "",
    purpose: "",
    quantity: "",
    meal_instruction: "",
    dosage_instruction: fields.dosage_instruction || "",
    additional_instructions: fields.additional_instructions || "",
    frequency: null,
    times: [],
    more: {
      quantity_supplied: fields.quantity || "",
      medicine_source: fields.manufacturer || "",
      expiry_date: fields.expiry_date || "",
      additional_notes: "",
    },
    source: "ocr",
    status: "draft",
    remindersEnabled: false,
    ocr: {
      ...fields,
      time: takeTime.value
    }
  });

  router.push("/elderly/medicine");
}

/* ---------- Cleanup ---------- */

onUnmounted(() => {
  controller?.abort();
  controller = null;

  clearImage();
});
</script>

<template>
  <div class="scan-page" role="dialog" aria-label="Add medicine">
    <!-- Header -->
    <header class="scan-top">
      <button
        v-if="step !== 'processing'"
        class="back-btn"
        type="button"
        aria-label="Go back"
        @click="back"
      >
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
        {{
          step === "capture" || step === "processing" || step === "error"
            ? "Scan medicine label"
            : step === "review"
              ? "Check the details"
              : "Confirm medicine"
        }}
      </h1>
    </header>

    <main class="scan-body">
      <!-- 1. CAPTURE -->
      <template v-if="step === 'capture'">
        <p class="lead">
          Place the label inside the frame, then check the photo before
          scanning.
        </p>

        <div class="photo-frame" :class="{ filled: previewUrl }">
          <img
            v-if="previewUrl"
            :src="previewUrl"
            alt="Photo of your medicine label"
          />

          <p v-else>
            No photo yet.<br />
            Take a photo or choose one from your gallery.
          </p>
        </div>

        <p v-if="fileError" class="msg-error" role="alert">
          {{ fileError }}
        </p>

        <ul class="tips">
          <li>Use good lighting and avoid glare</li>
          <li>Hold steady so the text is sharp</li>
          <li>JPG, PNG or WEBP, up to 10 MB</li>
        </ul>

        <p class="privacy">Your photo is only used to read the label.</p>

        <div class="btn-row">
          <button
            class="btn btn-soft"
            type="button"
            @click="cameraInput.click()"
          >
            Take photo
          </button>

          <button
            class="btn btn-soft"
            type="button"
            @click="galleryInput.click()"
          >
            Choose photo
          </button>
        </div>

        <input
          ref="cameraInput"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          capture="environment"
          hidden
          @change="onFileChosen"
        />

        <input
          ref="galleryInput"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          hidden
          @change="onFileChosen"
        />

        <button
          class="btn btn-main"
          type="button"
          :disabled="!file || isScanning"
          @click="scan"
        >
          Scan label
        </button>

        <button class="btn btn-text" type="button" @click="goManual">
          Enter details manually
        </button>
      </template>

      <!-- 2. PROCESSING -->
      <template v-else-if="step === 'processing'">
        <div class="center-block">
          <div class="spinner" role="status" aria-label="Loading"></div>

          <h2>Scanning medication information…</h2>

          <p class="lead">This can take a few seconds.</p>
        </div>

        <button class="btn btn-text" type="button" @click="cancelScan">
          Cancel
        </button>
      </template>

      <!-- 3. ERROR -->
      <template v-else-if="step === 'error'">
        <div class="center-block">
          <h2>We couldn't read the label</h2>

          <p class="msg-error" role="alert">
            {{ errorMessage }}
          </p>
        </div>

        <button class="btn btn-main" type="button" @click="step = 'capture'">
          Try again
        </button>

        <button class="btn btn-soft" type="button" @click="goManual">
          Enter details manually
        </button>
      </template>

      <!-- 4. REVIEW -->
      <template v-else-if="step === 'review'">
        <p class="lead">
          Compare with your label and fix anything that is wrong. Empty boxes
          were not found on the label.
        </p>

        <button
          v-if="previewUrl"
          class="thumb-card"
          type="button"
          @click="showZoom = true"
        >
          <img :src="previewUrl" alt="Your label photo" />

          <span>Your photo. Tap to zoom and compare.</span>
        </button>

        <div
          v-for="f in fieldDefs"
          :key="f.key"
          class="field"
          :class="{ missing: isMissing(f.key) }"
        >
          <label :for="'f-' + f.key">
            <span>
              {{ f.label }}
              <em v-if="f.required">(required)</em>
            </span>

            <span class="tag" :class="{ ok: !isMissing(f.key) }">
              {{ isMissing(f.key) ? "Please check" : "Information provided" }}
            </span>
          </label>

          <textarea
            v-if="f.type === 'textarea'"
            :id="'f-' + f.key"
            v-model="fields[f.key]"
            rows="3"
            placeholder="Not found. Type it if shown on the label."
          ></textarea>

          <input
            v-else
            :id="'f-' + f.key"
            v-model="fields[f.key]"
            type="text"
            :placeholder="
              f.hint
                ? 'Not found. ' + f.hint
                : 'Not found. Type it if shown on the label.'
            "
          />
        </div>

        <p v-if="!canContinue" class="hint">
          Enter the medicine name to continue.
        </p>

        <button
          class="btn btn-main"
          type="button"
          :disabled="!canContinue"
          @click="toConfirm"
        >
          Continue
        </button>

        <button class="btn btn-soft" type="button" @click="rescan">
          {{ previewUrl ? "Rescan with a new photo" : "Scan a label instead" }}
        </button>
      </template>

      <!-- 5. CONFIRM -->
      <template v-else-if="step === 'confirm'">
        <p class="lead">Check the final details before saving.</p>

        <dl class="summary">
          <template v-for="f in fieldDefs" :key="f.key">
            <dt>{{ f.label }}</dt>

            <dd :class="{ na: isMissing(f.key) }">
              {{ isMissing(f.key) ? "Not provided" : fields[f.key] }}
            </dd>
          </template>
        </dl>

        <div class="field">
          <label for="take-time">
            <span>Time to take it</span>
          </label>

          <input id="take-time" v-model="takeTime" type="time" />
        </div>

        <label class="agree">
          <input v-model="agree" type="checkbox" />

          <span>I checked these details against my medicine label.</span>
        </label>

        <button
          class="btn btn-main"
          type="button"
          :disabled="!canSave || !canContinue"
          @click="save"
        >
          Save medicine
        </button>

        <button class="btn btn-soft" type="button" @click="step = 'review'">
          Back to edit
        </button>
      </template>
    </main>

    <!-- Photo Zoom -->
    <div v-if="showZoom" class="zoom" @click="showZoom = false">
      <img :src="previewUrl" alt="Zoomed label photo" />

      <button
        class="btn btn-main zoom-close"
        type="button"
        @click="showZoom = false"
      >
        Close
      </button>
    </div>
  </div>
</template>

<style scoped>
.scan-page {
  position: relative;
  width: 100%;
  height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--background);
  font-family: Poppins, sans-serif;
  box-sizing: border-box;
}

/* Header */
.scan-top {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 16px 6px;
  min-height: 56px;
}

.scan-top h1 {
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

/* Main Content */
.scan-body {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: 6px 16px 24px;
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-width: none;
  box-sizing: border-box;
}

.scan-body::-webkit-scrollbar {
  display: none;
}

.lead {
  margin: 0 0 12px;
  font-size: 13px;
  line-height: 1.5;
  color: var(--muted);
}

/* Image Capture */
.photo-frame {
  height: 220px;
  display: grid;
  place-items: center;
  margin-bottom: 10px;
  overflow: hidden;
  border: 3px dashed var(--primary);
  border-radius: 20px;
  background: white;
  text-align: center;
  font-size: 13px;
  color: var(--muted);
}

.photo-frame.filled {
  border-style: solid;
}

.photo-frame img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  background: #f7f4fb;
}

.photo-frame p {
  margin: 0;
  padding: 0 16px;
  line-height: 1.6;
}

.tips {
  margin: 4px 0 8px;
  padding-left: 18px;
  font-size: 12px;
  line-height: 1.7;
  color: var(--muted);
}

.privacy {
  margin: 0 0 12px;
  font-size: 11.5px;
  color: var(--muted);
}

/* Buttons */
.btn-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.btn {
  width: 100%;
  min-height: 52px;
  margin-top: 10px;
  padding: 12px;
  border: 0;
  border-radius: 16px;
  font: inherit;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
}

.btn-row .btn {
  margin-top: 0;
}

.btn-main {
  background: #8b5cc7;
  color: white;
}

.btn-soft {
  background: var(--lavender);
  color: var(--primary-dark);
}

.btn-text {
  background: transparent;
  color: var(--muted);
}

.btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.btn:focus-visible,
.back-btn:focus-visible,
.thumb-card:focus-visible,
input:focus-visible,
textarea:focus-visible {
  outline: 3px solid var(--primary-dark);
  outline-offset: 2px;
}

/* Processing and Error */
.center-block {
  margin: auto 0;
  text-align: center;
}

.center-block h2 {
  margin: 0 0 8px;
  font-size: 19px;
}

.spinner {
  width: 64px;
  height: 64px;
  margin: 0 auto 18px;
  border: 7px solid var(--lavender);
  border-top-color: #8b5cc7;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .spinner {
    animation: none;
  }
}

.msg-error {
  margin: 10px 0;
  padding: 12px 14px;
  border-radius: 14px;
  background: #fbe4e1;
  color: #b3372a;
  font-size: 13px;
  line-height: 1.5;
}

/* Review Form */
.thumb-card {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  margin-bottom: 4px;
  padding: 8px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: white;
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.thumb-card img {
  width: 56px;
  height: 56px;
  flex-shrink: 0;
  border-radius: 10px;
  object-fit: cover;
}

.thumb-card span {
  font-size: 12.5px;
  color: var(--muted);
}

.field {
  margin-top: 12px;
}

.field label {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 5px;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--muted);
}

.field label em {
  font-style: normal;
  font-weight: 500;
}

.field input,
.field textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 12px;
  border: 1.5px solid var(--border);
  border-radius: 12px;
  background: white;
  color: var(--text);
  font: inherit;
  font-size: 15px;
}

.field textarea {
  resize: none;
}

.field.missing input,
.field.missing textarea {
  border-color: #e0a93a;
  background: #fffaf0;
}

.tag {
  flex-shrink: 0;
  padding: 3px 9px;
  border-radius: 7px;
  background: #fff2d9;
  color: #986300;
  font-size: 10.5px;
  font-weight: 600;
}

.tag.ok {
  background: #e5f6e9;
  color: #258647;
}

.hint {
  margin: 12px 0 0;
  font-size: 12px;
  color: #986300;
}

/* Confirmation */
.summary {
  margin: 0;
  padding: 6px 16px 14px;
  border: 1px solid var(--border);
  border-radius: 18px;
  background: white;
}

.summary dt {
  margin-top: 10px;
  font-size: 11.5px;
  color: var(--muted);
}

.summary dd {
  margin: 2px 0 0;
  font-size: 14.5px;
  font-weight: 600;
  overflow-wrap: anywhere;
}

.summary dd.na {
  color: #986300;
  font-weight: 500;
}

.agree {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin: 16px 0 4px;
  font-size: 13.5px;
  line-height: 1.5;
  cursor: pointer;
}

.agree input {
  width: 24px;
  height: 24px;
  flex-shrink: 0;
  margin: 0;
  accent-color: #8b5cc7;
}

/* Photo Zoom */
.zoom {
  position: absolute;
  inset: 0;
  z-index: 5;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 12px;
  padding: 16px;
  background: rgba(20, 15, 35, 0.92);
}

.zoom img {
  max-width: 100%;
  max-height: 75%;
  margin: 0 auto;
  object-fit: contain;
  border-radius: 12px;
}

.zoom-close {
  margin-top: 0;
}
</style>