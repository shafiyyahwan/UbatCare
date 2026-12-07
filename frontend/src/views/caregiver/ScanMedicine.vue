<script setup>
import { computed, ref, onUnmounted } from "vue";
import { useRouter } from "vue-router";
import { useScanDraft } from "../../composables/useScanDraft";

const router = useRouter();
const { setDraft } = useScanDraft();

/* ---------- Configuration ---------- */

const API_BASE_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:5000"
).replace(/\/+$/, "");

const API_URL = `${API_BASE_URL}/api/ocr`;

const MAX_SIZE = 10 * 1024 * 1024; // 10 MB
const SCAN_TIMEOUT_MS = 60000; // stop waiting after 60 seconds

const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"];

/* ---------- State ---------- */

// capture | processing | error
const step = ref("capture");

const file = ref(null);
const previewUrl = ref("");

const fileError = ref("");
const errorMessage = ref("");

const cameraInput = ref(null);
const galleryInput = ref(null);

let controller = null;

const isScanning = computed(() => step.value === "processing");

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

    // Validate the response before using the extracted information.
    const validData =
      result?.data &&
      typeof result.data === "object" &&
      !Array.isArray(result.data);

    if (response.ok && result?.success === true && validData) {
      // Hand the result and the photo to the medicine form. The form
      // takes over the photo, so it must not be revoked here.
      const photoUrl = previewUrl.value;
      previewUrl.value = "";
      file.value = null;

      setDraft(result.data, photoUrl);

      router.push({ name: "CaregiverManualMedicine", query: { scan: "1" } });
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

function goManual() {
  router.push({ name: "CaregiverManualMedicine" });
}

function back() {
  if (step.value === "error") {
    step.value = "capture";
  } else {
    router.push({ name: "CaregiverMedicines" });
  }
}

/* ---------- Cleanup ---------- */

onUnmounted(() => {
  controller?.abort();
  controller = null;

  clearImage();
});
</script>

<template>
  <div class="scan-page">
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

      <h1>Scan medicine label</h1>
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
    </main>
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

/* Keeps the photo frame from being squashed on small screens */
.scan-body > * {
  flex-shrink: 0;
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
.back-btn:focus-visible {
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
</style>