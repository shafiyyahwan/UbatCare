<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from "vue";
import { onAuthStateChanged, signOut } from "firebase/auth";
import { useRouter } from "vue-router";
import { doc, getDoc, updateDoc, FieldPath } from "firebase/firestore";
import { auth, db } from "../../firebase";
import { displayName } from "../../utils/format";
import defPfp1 from "../../assets/1.png";
import defPfp2 from "../../assets/2.png";
import defPfp3 from "../../assets/3.png";
import defPfp4 from "../../assets/4.png";
import caregiverPfp1 from "../../assets/5.png";
import caregiverPfp2 from "../../assets/6.png";
import caregiverPfp3 from "../../assets/7.png";
import caregiverPfp4 from "../../assets/8.png";

const caregiverAvatars = [
  caregiverPfp1,
  caregiverPfp2,
  caregiverPfp3,
  caregiverPfp4,
];

const profile = ref({
  name: "",
  email: "",
  dob: "",
  avatar: null,
  photo: "",
  pairingCode: "",
});

const caregivers = ref([]);
async function fetchConnectedCaregivers() {
  const user = auth.currentUser;
  if (!user) return;

  try {
    const token = await user.getIdToken();

    const response = await fetch(
      import.meta.env.VITE_API_URL + "/api/pairing/connected",
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      },
    );

    const result = await response.json();

    if (!response.ok || !result.success) {
      throw new Error(result.message);
    }

    if (auth.currentUser?.uid === user.uid) {
      caregivers.value = Array.isArray(result.data) ? result.data : [];
    }
  } catch (err) {
    console.error("Failed to fetch caregivers:", err);
  }
}
const pendingRequests = ref([]); // Backend integration pending
async function fetchPendingRequests() {
  const user = auth.currentUser;
  if (!user) return;

  try {
    const token = await user.getIdToken();

    const response = await fetch(import.meta.env.VITE_API_URL + "/api/pairing/pending", {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    const result = await response.json();

    if (!response.ok || !result.success) {
      throw new Error(result.message);
    }

    if (auth.currentUser?.uid === user.uid) {
      pendingRequests.value = Array.isArray(result.data) ? result.data : [];
    }
  } catch (err) {
    console.error("Failed to fetch requests:", err);
  }
}
const responding = ref(false);

async function respondRequest(requestId, action) {
  if (responding.value) return;

  responding.value = true;

  try {
    const user = auth.currentUser;

    if (!user) {
      throw new Error("Please sign in again.");
    }

    const token = await user.getIdToken();

    const response = await fetch(import.meta.env.VITE_API_URL + "/api/pairing/respond", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        requestId: requestId,
        action: action,
      }),
    });

    const result = await response.json();

    if (!response.ok || !result.success) {
      throw new Error(result.message);
    }

    await fetchPendingRequests();
    await fetchConnectedCaregivers();

    alert(
      action === "approve"
        ? "Caregiver request approved."
        : "Caregiver request rejected.",
    );
  } catch (err) {
    alert(err.message || "Failed to process request.");
  } finally {
    responding.value = false;
  }
}
const caregiverMenu = ref(null);
const caregiverNotifications = ref({});
const notificationError = ref("");
const notificationSaving = ref(false);
function openCaregiverMenu(id) {
  notificationError.value = "";
  caregiverMenu.value = caregiverMenu.value === id ? null : id;
}
async function toggleCaregiverNotification(id, enabled) {
  const user = auth.currentUser;
  if (!user || !preferencesReady.value || notificationSaving.value || !caregivers.value.some(c => c.id === id)) return;
  notificationSaving.value = true;
  notificationError.value = "";
  const previous = { ...caregiverNotifications.value };
  caregiverNotifications.value = { ...previous, [id]: enabled };
  try {
    await updateDoc(doc(db, "users", user.uid), new FieldPath("caregiverNotifications", id), enabled);
  } catch (err) {
    if (auth.currentUser?.uid === user.uid) {
      caregiverNotifications.value = previous;
      notificationError.value = "Unable to save preference. Please try again.";
    }
  } finally {
    notificationSaving.value = false;
  }
}
watch(caregivers, (list) => {
  if (!list.some((c) => c.id === caregiverMenu.value))
    caregiverMenu.value = null;
});
const modal = ref(""),
  draft = ref({}),
  selected = ref(0),
  photo = ref(""),
  active = ref(null),
  code = ref(""),
  copied = ref(false),
  error = ref("");
const router = useRouter();
const expiresAt = ref(null);
const now = ref(Date.now());

let countdownTimer;
let requestTimer;

onMounted(() => {
  countdownTimer = setInterval(() => {
    now.value = Date.now();
  }, 1000);

  fetchPendingRequests();
  fetchConnectedCaregivers();

  requestTimer = setInterval(() => {
    fetchPendingRequests();
    fetchConnectedCaregivers();
  }, 5000);
});

onUnmounted(() => {
  clearInterval(countdownTimer);
  clearInterval(requestTimer);
});

const remainingSeconds = computed(() => {
  if (!expiresAt.value) return 0;

  return Math.max(0, Math.ceil((expiresAt.value - now.value) / 1000));
});

const countdown = computed(() => {
  const minutes = Math.floor(remainingSeconds.value / 60);
  const seconds = remainingSeconds.value % 60;

  return `${minutes}:${String(seconds).padStart(2, "0")}`;
});
const avatars = [
  { index: 0, src: defPfp1, label: "Default avatar 1" },
  { index: 1, src: defPfp2, label: "Default avatar 2" },
  { index: 2, src: defPfp3, label: "Default avatar 3" },
  { index: 3, src: defPfp4, label: "Default avatar 4" },
];
const UPLOAD_INDEX = 4;
const photoInput = ref(null);
const picture = computed(
  () =>
    profile.value.photo ||
    avatars.find((a) => a.index === profile.value.avatar)?.src ||
    "",
);
function openEdit() {
  draft.value = {
    ...profile.value,
    // Display-only: show the capitalised name in the edit form.
    name: displayName(profile.value.name),
  };
  modal.value = "edit";
}
function openPhoto() {
  selected.value = profile.value.photo
    ? UPLOAD_INDEX
    : avatars.some((a) => a.index === profile.value.avatar)
      ? profile.value.avatar
      : 0;
  photo.value = profile.value.photo;
  error.value = "";
  modal.value = "photo";
}
function triggerUpload() {
  photoInput.value?.click();
}
function upload(e) {
  const file = e.target.files?.[0];
  if (!file) return;
  if (
    !["image/jpeg", "image/png", "image/webp"].includes(file.type) ||
    file.size > 1500000
  ) {
    error.value = "Choose a JPG, PNG or WebP under 1.5 MB.";
    e.target.value = "";
    return;
  }
  const reader = new FileReader();
  reader.onload = () => {
    photo.value = reader.result;
    selected.value = UPLOAD_INDEX;
    error.value = "";
  };
  reader.readAsDataURL(file);
  // Allow re-selecting the same file later.
  e.target.value = "";
}
function connect() {
  code.value = "";
  copied.value = false;
  modal.value = "connect";
}
async function generateCode() {
  error.value = "";

  try {
    const user = auth.currentUser;

    if (!user) {
      error.value = "Please sign in again.";
      return;
    }

    const token = await user.getIdToken();

    const response = await fetch(import.meta.env.VITE_API_URL + "/api/pairing/generate", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    const result = await response.json();

    if (!response.ok || !result.success) {
      throw new Error(result.message);
    }

    code.value = result.data.code;
    expiresAt.value = new Date(result.data.expiresAt).getTime();
    now.value = Date.now();
    copied.value = false;
  } catch (err) {
    error.value = err.message || "Failed to generate code.";
  }
}
async function copy() {
  try {
    await navigator.clipboard.writeText(code.value);
    copied.value = true;
  } catch {
    copied.value = false;
  }
}
async function saveEdit() {
  const user = auth.currentUser;
  if (!user) return;

  try {
    const updates = {
      name: draft.value.name.trim(),
      dob: draft.value.dob,
    };

    await updateDoc(doc(db, "users", user.uid), updates);

    profile.value = {
      ...profile.value,
      ...updates,
    };

    modal.value = "";
  } catch (err) {
    console.error(err);
    alert("Failed to update profile.");
  }
}
async function savePhoto() {
  const user = auth.currentUser;
  if (!user) return;

  try {
    if (selected.value !== UPLOAD_INDEX) {
      await updateDoc(doc(db, "users", user.uid), {
        avatar: selected.value,
      });
    }

    profile.value = {
      ...profile.value,
      avatar:
        selected.value === UPLOAD_INDEX ? profile.value.avatar : selected.value,
      photo: photo.value,
    };

    modal.value = "";
  } catch (err) {
    console.error(err);
    error.value = "Failed to save profile picture.";
  }
}
const disconnecting = ref(false);
const disconnectError = ref("");

async function remove() {
  if (!active.value?.id || disconnecting.value) return;
  const linkedUserId = active.value.id;
  disconnecting.value = true;
  disconnectError.value = "";
  try {
    const user = auth.currentUser;
    if (!user) throw new Error("Please sign in again.");
    const token = await user.getIdToken();
    const response = await fetch(
      import.meta.env.VITE_API_URL + "/api/pairing/disconnect",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ linkedUserId }),
      },
    );
    const result = await response.json();
    if (!response.ok || !result.success)
      throw new Error(result.message || "Failed to disconnect.");
    if (auth.currentUser?.uid !== user.uid) return;
    caregivers.value = caregivers.value.filter((c) => c.id !== linkedUserId);
    modal.value = "";
    active.value = null;
    await Promise.all([fetchConnectedCaregivers(), fetchPendingRequests()]);
  } catch (err) {
    disconnectError.value = err.message || "Failed to disconnect.";
  } finally {
    disconnecting.value = false;
  }
}
const fields = [
  ["name", "Name"],
  ["email", "Email address"],
  ["dob", "Date of birth"],
];
/* ---------- Medication Reminder Settings ---------- */

const REMINDER_BEFORE_OPTIONS = [15, 30, 60];
const OVERDUE_HIDE_OPTIONS = [15, 30, 60];

const DEFAULT_REMINDER = { enabled: true, beforeMinutes: 15, overdueHideMinutes: 30, sound: true };
const preferencesReady = ref(false);
const reminderSaving = ref(false);
function normaliseReminder(data = {}) {
  const valid = v => Number.isInteger(v) && v >= 1 && v <= 60;
  return {
    enabled: typeof data?.enabled === "boolean" ? data.enabled : true,
    beforeMinutes: valid(data?.beforeMinutes) ? data.beforeMinutes : 15,
    overdueHideMinutes: valid(data?.overdueHideMinutes) ? data.overdueHideMinutes : 30,
    sound: typeof data?.sound === "boolean" ? data.sound : true,
  };
}
const savedReminder = ref({ ...DEFAULT_REMINDER });
const reminderDraft = ref({ ...DEFAULT_REMINDER });

const reminderExpanded = ref(false);
const beforeCustom = ref(
  !REMINDER_BEFORE_OPTIONS.includes(reminderDraft.value.beforeMinutes),
);
const overdueCustom = ref(
  !OVERDUE_HIDE_OPTIONS.includes(reminderDraft.value.overdueHideMinutes),
);
const reminderSaved = ref(false);
const reminderError = ref("");
watch(
  reminderDraft,
  () => {
    reminderSaved.value = false;
    reminderError.value = "";
  },
  { deep: true },
);
function openSettings() {
  reminderDraft.value = { ...savedReminder.value };
  beforeCustom.value = !REMINDER_BEFORE_OPTIONS.includes(reminderDraft.value.beforeMinutes);
  overdueCustom.value = !OVERDUE_HIDE_OPTIONS.includes(reminderDraft.value.overdueHideMinutes);
  reminderExpanded.value = false;
  reminderSaved.value = false;
  reminderError.value = "";
  modal.value = "settings";
}
async function saveReminderSettings() {
  const user = auth.currentUser;
  if (!user || !preferencesReady.value || reminderSaving.value) return;
  reminderError.value = "";
  reminderSaved.value = false;
  const values = [
    reminderDraft.value.beforeMinutes,
    reminderDraft.value.overdueHideMinutes,
  ];
  if (!values.every((v) => Number.isInteger(v) && v >= 1 && v <= 60)) {
    reminderError.value = "Enter a whole number between 1 and 60 minutes.";
    return;
  }
  reminderSaving.value = true;
  const payload = { ...reminderDraft.value };
  try {
    await updateDoc(doc(db, "users", user.uid), { reminderSettings: payload });
    if (auth.currentUser?.uid === user.uid) {
      savedReminder.value = payload;
      reminderSaved.value = true;
    }
  } catch (err) {
    reminderError.value = "Unable to save settings. Please try again.";
  } finally {
    reminderSaving.value = false;
  }
}

async function logout() {
  try {
    await signOut(auth);
    modal.value = "";
    await router.replace("/login");
  } catch (err) {
    console.error("Logout failed:", err);
    alert("Failed to log out.");
  }
}
const unsubscribe = onAuthStateChanged(auth, async (user) => {
  preferencesReady.value = false;
  caregiverNotifications.value = {};
  savedReminder.value = { ...DEFAULT_REMINDER };
  if (!user) return;

  try {
    const snapshot = await getDoc(doc(db, "users", user.uid));

    if (auth.currentUser?.uid !== user.uid) return;
    if (snapshot.exists()) {
      const data = snapshot.data();
      savedReminder.value = normaliseReminder(data.reminderSettings);
      caregiverNotifications.value = data.caregiverNotifications || {};
      preferencesReady.value = true;
      profile.value = {
        ...profile.value,
        ...snapshot.data(),
        email: user.email || "",
        avatar: snapshot.data().avatar ?? 0,
        photo: "",
      };
    }
  } catch (err) {
    console.error("Failed to load profile:", err);
  }
});

onUnmounted(() => unsubscribe());


</script>
<template>
  <div class="profile-page uc-profile-content">
    <header class="profile-heading">
      <h1>My Profile</h1>
      <button
        class="icon settings-icon"
        aria-label="Settings"
        @click="openSettings"
      >
        <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path
            fill-rule="evenodd"
            d="M19.43 12.98c.04-.32.07-.64.07-.98s-.03-.66-.08-.98l2.11-1.65-2-3.46-2.49 1a7.3 7.3 0 0 0-1.69-.98L15 3H9l-.35 2.93c-.61.24-1.17.57-1.69.98l-2.49-1-2 3.46 2.11 1.65a6.5 6.5 0 0 0 0 1.96l-2.11 1.65 2 3.46 2.49-1c.52.41 1.08.74 1.69.98L9 21h6l.35-2.93c.61-.24 1.17-.57 1.69-.98l2.49 1 2-3.46-2.1-1.65zM12 15.5a3.5 3.5 0 1 1 0-7 3.5 3.5 0 0 1 0 7z"
          />
        </svg>
      </button>
    </header>
    <section class="profile-hero">
      <button
        class="portrait"
        aria-label="Change profile picture"
        @click="openPhoto"
      >
        <img v-if="picture" :src="picture" alt="Profile picture" /><span
          v-else
          class="avatar-placeholder"
          >{{ profile.name.charAt(0) || "?" }}</span
        ><span class="camera"
          ><svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <path d="M3 7h5l2-3h4l2 3h5v14H3z" />
            <circle cx="12" cy="13" r="4" /></svg
        ></span>
      </button>
      <h2>{{ displayName(profile.name) }}</h2>
      <span class="role">Elderly Account</span>
    </section>
    <section class="profile-panel">
      <div class="profile-heading">
        <h2>Personal Information</h2>
        <button class="edit-btn" @click="openEdit">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
            aria-hidden="true"
          >
            <path d="m15 5 4 4M4 20l4-1 12-12-4-4L4 15z" />
          </svg>
          Edit
        </button>
      </div>
      <div v-for="[key, label] in fields" :key="key" class="field">
        <small>{{ label }}</small
        ><strong>{{
            key === "name" ? displayName(profile[key]) || "Not provided" : profile[key] || "Not provided"
          }}</strong>
      </div>
    </section>
    <section class="profile-panel caregivers-card">
      <div class="profile-heading">
        <h2>My Caregivers</h2>
        <button
          class="edit-btn"
          type="button"
          aria-label="Add caregiver"
          @click="connect"
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <circle cx="9" cy="7" r="4" />
            <path d="M2 21v-2a7 7 0 0 1 14 0v2M19 8v6M16 11h6" />
          </svg>
          Add
        </button>
      </div>
      <div v-for="r in pendingRequests" :key="r.id" class="caregiver">
        <img
          :src="caregiverAvatars[r.avatar] || caregiverPfp1"
          alt="Caregiver profile picture"
        />
        <div class="grow">
          <strong class="caregiver-name">
            {{ displayName(r.caregiverName) }}
          </strong>
          <span class="pending">Pending</span>
        </div>
        <button
          class="request-action approve"
          :disabled="responding"
          aria-label="Approve request"
          @click="respondRequest(r.id, 'approve')"
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="m5 12 4 4L19 6" />
          </svg>
        </button>

        <button
          class="request-action reject"
          :disabled="responding"
          aria-label="Reject request"
          @click="respondRequest(r.id, 'reject')"
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
          >
            <path d="m6 6 12 12M18 6 6 18" />
          </svg>
        </button>
      </div>
      <p v-if="!caregivers.length && !pendingRequests.length" class="muted">
        No caregivers connected yet.
      </p>
      <div v-for="c in caregivers" :key="c.id" class="caregiver-entry">
        <div class="caregiver caregiver-main">
          <img
            :src="caregiverAvatars[c.avatar] || caregiverPfp1"
            alt="Caregiver profile picture"
          />
          <div class="grow">
            <strong class="caregiver-name">{{ displayName(c.name) }}</strong>
            <span class="connected">Connected</span>
          </div>
          <button
            type="button"
            class="caregiver-more"
            :aria-label="'Options for ' + c.name"
            :aria-expanded="caregiverMenu === c.id"
            @click="openCaregiverMenu(c.id)"
          >
            <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
              <circle cx="12" cy="5" r="2" />
              <circle cx="12" cy="12" r="2" />
              <circle cx="12" cy="19" r="2" />
            </svg>
          </button>
        </div>
        <div v-if="caregiverMenu === c.id" class="caregiver-menu">
          <div class="caregiver-menu-row">
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              aria-hidden="true"
            >
              <path
                d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"
              />
            </svg>
            <span class="grow">Notifications</span>
            <label class="switch"
              ><input
                type="checkbox"
                :checked="caregiverNotifications[c.id] === true"
                :disabled="!preferencesReady || notificationSaving"
                @change="
                  toggleCaregiverNotification(c.id, $event.target.checked)
                "
                :aria-label="'Notifications for ' + c.name" /><span
                class="slider"
              ></span
            ></label>
          </div>
          <p v-if="notificationError" role="alert">{{ notificationError }}</p>
          <button
            type="button"
            class="caregiver-menu-row disconnect-option"
            @click="
              active = c;
              disconnectError = '';
              caregiverMenu = null;
              modal = 'disconnect';
            "
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              aria-hidden="true"
            >
              <circle cx="9" cy="7" r="4" />
              <path d="M2 21v-2a7 7 0 0 1 14 0v2M16 11h6" />
            </svg>
            Disconnect caregiver
          </button>
        </div>
      </div>
    </section>
    <button class="danger" @click="modal = 'logout'">Log Out</button>
    <Teleport to=".phone-screen">
      <div
        v-if="modal"
        class="uc-overlay"
        @click.self="!disconnecting && (modal = '')"
      >
        <section class="uc-sheet" role="dialog" aria-modal="true">
          <button
            class="close"
            aria-label="Close"
            :disabled="disconnecting"
            @click="modal = ''"
          >
            ×
          </button>
          <template v-if="modal === 'photo'"
            ><h2>Choose Profile Picture</h2>
            <small
              >Uploaded photos are temporary until storage is connected.</small
            >
            <p v-if="error">{{ error }}</p>
            <input
              ref="photoInput"
              type="file"
              accept="image/png,image/jpeg,image/webp"
              class="visually-hidden"
              aria-label="Upload a profile photo"
              @change="upload"
            />
            <div class="avatars">
              <button
                v-for="avatar in avatars"
                :key="avatar.index"
                :class="{ chosen: !photo && selected === avatar.index }"
                :aria-label="avatar.label"
                @click="
                  selected = avatar.index;
                  photo = '';
                "
              >
                <img :src="avatar.src" :alt="avatar.label" />
              </button>

              <button
                :class="{ chosen: !!photo }"
                aria-label="Upload your own photo"
                @click="triggerUpload"
              >
                <img v-if="photo" :src="photo" alt="Your uploaded photo" />
                <span v-else class="upload-plus" aria-hidden="true">+</span>
              </button>
            </div>
            <button class="primary" @click="savePhoto">
              Save Profile Picture
            </button></template
          >
          <form v-else-if="modal === 'edit'" @submit.prevent="saveEdit">
            <h2>Edit Profile</h2>
            <label v-for="[key, label] in fields" :key="key"
              >{{ label
              }}<input
                v-model="draft[key]"
                :disabled="key === 'email'"
                :type="
                  key === 'email'
                    ? 'email'
                    : key === 'dob'
                      ? 'date'
                      : key === 'phone'
                        ? 'tel'
                        : 'text'
                "
                :placeholder="
                  key === 'dob' ? undefined : `Enter ${label.toLowerCase()}`
                "
                :required="key === 'name'"
                :max="
                  key === 'dob'
                    ? new Date().toISOString().slice(0, 10)
                    : undefined
                " /></label
            ><button class="primary">Save Changes</button>
          </form>
          <template v-else-if="modal === 'connect'">
            <h2>Connect a Caregiver</h2>

            <p>
              Generate a temporary pairing code to connect with your caregiver.
            </p>

            <div v-if="code && remainingSeconds > 0" class="pair">
              <small>Your pairing code</small>
              <strong>{{ code }}</strong>
              <small>Expires in {{ countdown }}</small>
            </div>

            <p v-if="code && remainingSeconds === 0">
              Your pairing code has expired.
            </p>

            <button
              v-if="!code || remainingSeconds === 0"
              class="primary"
              @click="generateCode"
            >
              {{ code ? "Generate New Code" : "Generate Code" }}
            </button>

            <button v-else class="primary" @click="copy">
              {{ copied ? "Copied!" : "Copy Code" }}
            </button>

            <p v-if="error">{{ error }}</p>
          </template>
          <template v-else-if="modal === 'settings'">
            <h2>Settings</h2>
            <section class="reminder-settings">
              <button
                type="button"
                class="reminder-accordion"
                :aria-expanded="reminderExpanded"
                aria-controls="reminder-options"
                @click="reminderExpanded = !reminderExpanded"
              >
                <span class="accordion-label"
                  ><span class="accordion-icon"
                    ><svg
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      stroke-width="1.8"
                      aria-hidden="true"
                    >
                      <path
                        d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"
                      /></svg></span
                  >Medication Reminders</span
                ><svg
                  class="accordion-chevron"
                  :class="{ rotated: reminderExpanded }"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  aria-hidden="true"
                >
                  <path d="m6 9 6 6 6-6" />
                </svg>
              </button>
              <p v-if="!preferencesReady">Settings unavailable until your profile is loaded.</p>
              <fieldset v-if="reminderExpanded" id="reminder-options" :disabled="!preferencesReady || reminderSaving" style="border:0;padding:0;margin:0;min-width:0">
                <div class="reminder-row">
                  <div class="reminder-text">
                    <strong>Enable reminders</strong>
                    <small>Receive medication reminders</small>
                  </div>
                  <label class="switch">
                    <input v-model="reminderDraft.enabled" type="checkbox" />
                    <span class="slider"></span>
                    <span class="visually-hidden">Medication reminders</span>
                  </label>
                </div>

                <div
                  class="reminder-row"
                  :class="{ disabled: !reminderDraft.enabled }"
                >
                  <div class="reminder-text">
                    <strong>Remind me before</strong>
                    <small>Before the scheduled dose</small>
                  </div>

                  <div
                    class="choice-row"
                    role="group"
                    aria-label="Remind me before"
                  >
                    <button
                      v-for="minutes in REMINDER_BEFORE_OPTIONS"
                      :key="minutes"
                      type="button"
                      class="choice-btn"
                      :class="{
                        active:
                          !beforeCustom &&
                          reminderDraft.beforeMinutes === minutes,
                      }"
                      :disabled="!reminderDraft.enabled"
                      :aria-pressed="
                        !beforeCustom && reminderDraft.beforeMinutes === minutes
                      "
                      @click="
                        beforeCustom = false;
                        reminderDraft.beforeMinutes = minutes;
                        reminderSaved = false;
                      "
                    >
                      {{ minutes }}m
                    </button>
                    <button
                      type="button"
                      class="choice-btn"
                      :class="{ active: beforeCustom }"
                      :aria-pressed="beforeCustom"
                      :disabled="!reminderDraft.enabled"
                      @click="
                        beforeCustom = true;
                        reminderSaved = false;
                      "
                    >
                      Custom
                    </button>
                  </div>
                  <label v-if="beforeCustom" class="custom-minutes"
                    >Minutes (1–60)
                    <input
                      type="number"
                      min="1"
                      max="60"
                      step="1"
                      v-model.number="reminderDraft.beforeMinutes"
                      :disabled="!reminderDraft.enabled"
                    />
                  </label>
                </div>

                <div
                  class="reminder-row"
                  :class="{ disabled: !reminderDraft.enabled }"
                >
                  <div class="reminder-text">
                    <strong>Hide overdue reminder after</strong>
                    <small>After the scheduled dose (display only)</small>
                  </div>

                  <div
                    class="choice-row"
                    role="group"
                    aria-label="Hide overdue reminder after"
                  >
                    <button
                      v-for="minutes in OVERDUE_HIDE_OPTIONS"
                      :key="minutes"
                      type="button"
                      class="choice-btn"
                      :class="{
                        active:
                          !overdueCustom &&
                          reminderDraft.overdueHideMinutes === minutes,
                      }"
                      :disabled="!reminderDraft.enabled"
                      :aria-pressed="
                        !overdueCustom &&
                        reminderDraft.overdueHideMinutes === minutes
                      "
                      @click="
                        overdueCustom = false;
                        reminderDraft.overdueHideMinutes = minutes;
                        reminderSaved = false;
                      "
                    >
                      {{ minutes }}m
                    </button>
                    <button
                      type="button"
                      class="choice-btn"
                      :class="{ active: overdueCustom }"
                      :aria-pressed="overdueCustom"
                      :disabled="!reminderDraft.enabled"
                      @click="
                        overdueCustom = true;
                        reminderSaved = false;
                      "
                    >
                      Custom
                    </button>
                  </div>
                  <label v-if="overdueCustom" class="custom-minutes"
                    >Minutes (1–60)
                    <input
                      type="number"
                      min="1"
                      max="60"
                      step="1"
                      v-model.number="reminderDraft.overdueHideMinutes"
                      :disabled="!reminderDraft.enabled"
                    />
                  </label>
                </div>

                <div class="reminder-row">
                  <div class="reminder-text">
                    <strong>Reminder sound</strong>
                    <small>Play a sound with each reminder</small>
                  </div>
                  <label class="switch">
                    <input
                      v-model="reminderDraft.sound"
                      type="checkbox"
                      :disabled="!reminderDraft.enabled"
                    />
                    <span class="slider"></span>
                    <span class="visually-hidden">Reminder sound</span>
                  </label>
                </div>

                <p v-if="reminderError" role="alert">{{ reminderError }}</p>
                <button
                  class="primary save-reminder"
                  type="button"
                  :disabled="!preferencesReady || reminderSaving"
                  @click="saveReminderSettings"
                >
                  {{ reminderSaving ? "Saving..." : reminderSaved ? "Saved!" : "Save Settings" }}
                </button>
              </fieldset>
            </section>
          </template>
          <template v-else-if="modal === 'caregiver'"
            ><h2>{{ displayName(active.name) }}</h2>
            <p>{{ active.relationship }} · Connected</p>
            <button class="danger" @click="modal = 'disconnect'">
              Disconnect Caregiver
            </button></template
          >
          <template v-else-if="modal === 'disconnect'"
            ><h2>Disconnect caregiver?</h2>
            <p>Remove {{ displayName(active.name) }} from your caregiver list?</p>
            <p v-if="disconnectError" role="alert" style="color: #bd4053">
              {{ disconnectError }}
            </p>
            <button class="danger" @click="remove" :disabled="disconnecting">
              {{ disconnecting ? "Disconnecting..." : "Disconnect" }}</button
            ><button
              class="outline"
              :disabled="disconnecting"
              @click="modal = ''"
            >
              Cancel
            </button></template
          >
          <template v-else-if="modal === 'logout'">
            <h2>Log out?</h2>

            <button class="danger" @click="logout">Log Out</button>

            <button class="outline" @click="modal = ''">Cancel</button>
          </template>
        </section>
      </div>
    </Teleport>
  </div>
</template>
<style scoped>
.profile-page,
.uc-sheet {
  --purple: #8965b6;
  --ink: #30233f;
  font-family: "Poppins", sans-serif;
  font-size: 14px;
  color: var(--text, #30233f);
  box-sizing: border-box;
}

.profile-page.uc-profile-content {
  position: relative;
  inset: auto;
  display: block;
  flex: 0 0 auto;
  width: 100%;
  max-width: 100%;
  min-width: 0;
  height: auto;
  min-height: 0;
  max-height: none;
  margin: 0;
  padding: 0 16px 16px;
  overflow: visible;
  background: transparent;
}

.profile-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.profile-page > .profile-heading {
  margin-bottom: 16px;
}

.profile-page h1 {
  margin: 0;
  font-size: 23px;
  font-weight: 600;
  color: var(--text);
}

.profile-page h2 {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
}

.profile-page h3 {
  font-size: 15px;
}

button {
  font: inherit;
  cursor: pointer;
}

small,
.muted {
  color: var(--muted, #776b86);
  font-size: 12px;
}

strong {
  font-size: 14px;
  overflow-wrap: anywhere;
}

/* ---------- Profile hero ---------- */

.profile-hero {
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
  text-align: center;
  background: #e8ddf8;
  border-radius: 22px;
  padding: 24px 16px;
  margin: 0 0 16px;
}

.profile-hero h2 {
  font-size: 22px;
  font-weight: 600;
  margin: 12px 0 6px;
  overflow-wrap: anywhere;
}

.portrait {
  position: relative;
  width: 108px;
  height: 108px;
  box-sizing: border-box;
  padding: 0;
  border: none;
  border-radius: 50%;
  background: white;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto;
}

.portrait img {
  position: absolute;
  inset: 1px;
  width: calc(100% - 2px);
  height: calc(100% - 2px);
  border-radius: 50%;
  object-fit: cover;
  object-position: center;
  display: block;
}

.camera {
  position: absolute;
  bottom: 0;
  right: -5px;
  z-index: 1;
  background: var(--purple);
  color: white;
  border: 2px solid white;
  border-radius: 50%;
  padding: 7px;
  display: flex;
}

.camera svg,
.icon svg {
  width: 22px;
  height: 22px;
}

.role {
  display: table;
  margin: 0 auto;
  background: #f5effc;
  border-radius: 20px;
  padding: 5px 12px;
  font-size: 12px;
  color: #76519f;
}

/* ---------- Profile panels ---------- */

.profile-panel {
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
  background: white;
  border-radius: 18px;
  padding: 16px;
  margin: 0 0 16px;
  box-shadow: 0 3px 12px #513c7010;
}

.profile-panel > .profile-heading {
  margin-bottom: 8px;
}

.profile-panel > .profile-heading h2 {
  margin: 0;
}

.field {
  display: grid;
  gap: 4px;
  padding: 11px 0;
  border-bottom: 1px solid #eee9f4;
}

.field:last-child {
  border-bottom: none;
}

/* ---------- Caregivers ---------- */

.caregiver {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 0;
  border-bottom: 1px solid #eee9f4;
}

.caregiver:last-child {
  border-bottom: none;
}

.caregiver img {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  object-fit: cover;
}

.grow {
  flex: 1;
  min-width: 0;
  display: grid;
  gap: 4px;
}

.connected {
  color: #39734c;
  background: #e5f4e9;
  border-radius: 12px;
  padding: 3px 8px;
  width: fit-content;
  font-size: 11px;
}

.caregivers-card > .muted {
  margin: 0;
}

.avatar-placeholder,
.caregiver-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  background: #e8ddf8;
  color: #76519f;
  border-radius: 50%;
  font-size: 30px;
  font-weight: 600;
  text-align: center;
  aspect-ratio: 1;
  width: 100%;
}

.portrait .avatar-placeholder {
  height: 100%;
}

.caregiver-placeholder {
  font-size: 18px;
  width: 48px;
  flex: 0 0 48px;
}

/* ---------- Buttons ---------- */

.icon {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border: 0;
  background: transparent;
  color: var(--purple);
  font-size: 25px;
  padding: 8px;
  min-width: 44px;
  min-height: 44px;
}

.settings-icon {
  padding: 0;
}

.settings-icon svg {
  width: 26px;
  height: 26px;
}

.edit-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
  width: auto;
  background: transparent;
  border: none;
  color: var(--purple);
  font-size: 13px;
  font-weight: 600;
  min-height: 44px;
  padding: 8px;
}

.edit-btn svg {
  width: 16px;
  height: 16px;
}

.primary,
.outline,
.danger {
  box-sizing: border-box;
  border-radius: 12px;
  padding: 12px 16px;
  font-weight: 600;
  min-height: 44px;
}

.primary {
  background: var(--purple);
  color: white;
  border: 0;
  width: 100%;
}

.outline {
  background: transparent;
  border: 1px solid var(--purple);
  color: var(--purple);
  width: 100%;
}

.danger {
  background: white;
  color: #bd4053;
  border: 1px solid #e6a6ae;
  width: 100%;
}

/* ---------- Popup overlay ---------- */

.uc-overlay {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  box-sizing: border-box;
  background: #241a3b66;
  z-index: 1000;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  overflow: hidden;
}

.uc-sheet {
  position: relative;
  background: white;
  border-radius: 24px 24px 0 0;
  padding: 26px 20px;
  width: 100%;
  max-width: 100%;
  max-height: 85%;
  overflow-y: auto;
  overflow-x: hidden;
  overscroll-behavior: contain;
  scrollbar-width: none;
  display: grid;
  gap: 14px;
}

.uc-sheet::-webkit-scrollbar {
  display: none;
}

.uc-sheet h2 {
  margin: 0;
  padding-right: 30px;
  font-size: 20px;
  font-weight: 600;
}

.uc-sheet p {
  font-size: 14px;
  line-height: 1.6;
  margin: 0;
}

.close {
  position: absolute;
  right: 14px;
  top: 12px;
  border: 0;
  background: transparent;
  font-size: 28px;
  color: #675575;
  width: 44px;
  height: 44px;
}

/* ---------- Edit profile form ---------- */

.uc-sheet form {
  display: grid;
  gap: 14px;
  min-width: 0;
}

.uc-sheet label {
  display: grid;
  gap: 6px;
  font-size: 14px;
  font-weight: 600;
  min-width: 0;
}

.uc-sheet input:not([type="checkbox"]) {
  box-sizing: border-box;
  width: 100%;
  min-width: 0;
  border: 1px solid #ddd4e8;
  border-radius: 10px;
  padding: 12px;
  font-family: inherit;
  font-size: 14px;
  font-weight: 400;
  background: #faf8fd;
  color: #30233f;
}

.uc-sheet input::placeholder {
  color: #8a8195;
  opacity: 1;
  font-weight: 400;
}

.uc-sheet input:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

/* ---------- Avatar selection ---------- */

.avatars {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}

.avatars button {
  min-width: 0;
  aspect-ratio: 1;
  width: 100%;
  box-sizing: border-box;
  padding: 3px;
  border: 1px solid transparent;
  border-radius: 50%;
  background: transparent;
}

.avatars button.chosen {
  border-color: var(--purple);
  background: #f4eefb;
}

.avatars img {
  width: 100%;
  height: 100%;
  display: block;
  border-radius: 50%;
  object-fit: cover;
  object-position: center;
}

.upload-plus {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  box-sizing: border-box;
  border: 2px dashed var(--purple);
  border-radius: 50%;
  color: var(--purple);
  font-size: 28px;
  font-weight: 600;
}

.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

/* ---------- Medication Reminder Settings ---------- */

.reminder-settings .reminder-row {
  padding: 14px 0;
}

.reminder-settings .reminder-row + .reminder-row {
  border-top: 1px solid #eee9f4;
}

.reminder-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  transition: opacity 0.15s ease;
}

.reminder-row.disabled {
  opacity: 0.5;
}

.reminder-text {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.reminder-text strong {
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
}

.reminder-text small {
  font-size: 11.5px;
  line-height: 1.4;
  color: var(--muted);
}

/* Choice buttons (5m / 15m / 30m / 60m) */

.choice-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  flex-shrink: 0;
}

.choice-btn {
  min-width: 52px;
  min-height: 44px;
  padding: 8px 10px;
  border: 1.5px solid var(--border);
  border-radius: 12px;
  background: white;
  color: var(--muted);
  font: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: 0.15s ease;
}

.choice-btn.active {
  border-color: var(--purple);
  background: var(--purple);
  color: white;
}

.choice-btn:disabled {
  cursor: not-allowed;
}

.save-reminder {
  margin-top: 16px;
}

/* Toggle switch */

.switch {
  position: relative;
  width: 56px;
  height: 32px;
  flex-shrink: 0;
}

.switch input {
  position: absolute;
  opacity: 0;
  width: 100%;
  height: 100%;
  margin: 0;
  cursor: pointer;
}

.slider {
  position: absolute;
  inset: 0;
  border-radius: 999px;
  background: #d9d2e3;
  transition: 0.2s ease;
  pointer-events: none;
}

.slider::before {
  content: "";
  position: absolute;
  left: 4px;
  top: 4px;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: white;
  box-shadow: 0 1px 4px rgba(36, 26, 59, 0.25);
  transition: 0.2s ease;
}

.switch input:checked + .slider {
  background: var(--purple);
}

.switch input:checked + .slider::before {
  transform: translateX(24px);
}

.switch input:focus-visible + .slider {
  outline: 3px solid var(--purple);
  outline-offset: 2px;
}

@media (prefers-reduced-motion: reduce) {
  .slider,
  .slider::before,
  .choice-btn,
  .reminder-row {
    transition: none !important;
  }
}

/* ---------- Caregiver pairing ---------- */

.pair {
  background: #eee4fa;
  border-radius: 16px;
  padding: 20px;
  text-align: center;
  display: grid;
  gap: 8px;
}

.pair strong {
  font-size: 32px;
  letter-spacing: 4px;
  color: var(--purple);
}

/* ---------- Settings ---------- */

.uc-sheet .toggle {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid #eee9f4;
}

.toggle:last-child {
  border-bottom: none;
}

.toggle input {
  accent-color: var(--purple);
  width: 22px;
  height: 22px;
  flex-shrink: 0;
}

/* ---------- Accessibility ---------- */

button:focus-visible {
  outline: 2px solid var(--purple);
  outline-offset: 3px;
}
.request-action {
  width: 44px;
  height: 44px;
  min-width: 44px;
  padding: 0;
  border: none;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.request-action svg {
  width: 16px;
  height: 16px;
}

.request-action.approve {
  background: #e5f4e9;
  color: #39734c;
}

.request-action.reject {
  background: #fce8eb;
  color: #bd4053;
}
.request-action:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}
.caregiver-name {
  text-transform: capitalize;
}
.pending {
  color: #967019;
  background: #fff3cd;
  border-radius: 12px;
  padding: 3px 8px;
  width: fit-content;
  font-size: 11px;
}
.caregiver img {
  flex-shrink: 0;
}

.reminder-accordion {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  min-height: 44px;
  border: 0;
  background: #f5effc;
  color: var(--ink);
  border-radius: 12px;
  padding: 12px;
  font-weight: 600;
}
.reminder-settings .reminder-row:has(.choice-row) {
  flex-direction: column;
  align-items: stretch;
}
.reminder-settings .choice-row {
  flex-wrap: wrap;
}
.reminder-settings .custom-minutes {
  width: 100%;
}

.caregiver-entry {
  position: relative;
  border-bottom: 1px solid #eee9f4;
  padding: 4px 0;
}
.caregiver-entry:last-child {
  border-bottom: 0;
}
.caregiver-main {
  border: 0;
}
.caregiver-more {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--purple);
}
.caregiver-more svg,
.caregiver-menu-row svg,
.accordion-icon svg,
.accordion-chevron {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
}
.caregiver-menu {
  position: absolute;
  top: 65px;
  right: 0;
  z-index: 100;
  width: min(100%, 260px);
  box-sizing: border-box;
  border: 1px solid #e8e0ef;
  border-radius: 12px;
  padding: 4px 12px;
  background: white;
  box-shadow: 0 6px 20px #513c7026;
}
.caregiver-menu-row {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 52px;
  width: 100%;
  box-sizing: border-box;
  color: var(--ink);
  font-size: 13px;
  font-weight: 500;
}
.caregiver-menu-row svg {
  color: var(--purple);
}
.disconnect-option {
  border: 0;
  border-top: 1px solid #eee9f4;
  background: transparent;
  padding: 0;
  text-align: left;
  color: #bd4053;
}
.disconnect-option svg {
  color: inherit;
}
.accordion-label {
  display: flex;
  align-items: center;
  gap: 10px;
  text-align: left;
}
.accordion-icon {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  background: #eee4fa;
  color: var(--purple);
  border-radius: 10px;
  flex-shrink: 0;
}
.accordion-chevron.rotated {
  transform: rotate(180deg);
}
.reminder-accordion {
  background: white;
  padding: 8px 0;
  gap: 8px;
}
#reminder-options {
  border-top: 1px solid #eee9f4;
}
.reminder-settings .choice-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 6px;
  width: 100%;
}
.reminder-settings .choice-btn {
  min-width: 0;
  padding: 8px 2px;
  font-size: 12px;
  background: #f3edf9;
  border: 1px solid transparent;
}
.reminder-settings .choice-btn.active {
  background: var(--purple);
  color: white;
}
.switch {
  width: 46px;
  height: 26px;
}
.slider::before {
  width: 20px;
  height: 20px;
  left: 3px;
  top: 3px;
}
.switch input:checked + .slider::before {
  transform: translateX(20px);
}
.switch:has(input:disabled) {
  opacity: 0.5;
}
</style>
background: transparent;