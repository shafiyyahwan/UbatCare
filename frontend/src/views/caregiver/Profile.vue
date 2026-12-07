<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from "vue";
import { onAuthStateChanged, signOut } from "firebase/auth";
import { useRouter, useRoute } from "vue-router";
import { doc, getDoc, updateDoc } from "firebase/firestore";
import { auth, db } from "../../firebase";
import { displayName } from "../../utils/format";
import defPfp1 from "../../assets/5.png";
import defPfp2 from "../../assets/6.png";
import defPfp3 from "../../assets/7.png";
import defPfp4 from "../../assets/8.png";

import elderlyPfp1 from "../../assets/1.png";
import elderlyPfp2 from "../../assets/2.png";
import elderlyPfp3 from "../../assets/3.png";
import elderlyPfp4 from "../../assets/4.png";
const elderlyAvatars = [elderlyPfp1, elderlyPfp2, elderlyPfp3, elderlyPfp4];

const read = (key, fallback) => {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? fallback;
  } catch {
    return fallback;
  }
};
const profile = ref({
  name: "",
  email: "",
  dob: "",
  avatar: null,
  photo: "",
});

const unsubscribe = onAuthStateChanged(auth, async (user) => {
  if (!user) return;

  try {
    const snapshot = await getDoc(doc(db, "users", user.uid));

    if (snapshot.exists()) {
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

const caregivers = ref([]);
const pendingRequests = ref([]);
const familyError = ref("");
let familyTimer;
let fetchingFamily = false;

async function fetchFamily() {
  const user = auth.currentUser;
  if (!user || fetchingFamily) return;
  fetchingFamily = true;
  try {
    const token = await user.getIdToken();
    const headers = { Authorization: `Bearer ${token}` };
    const response = await fetch(import.meta.env.VITE_API_URL + "/api/pairing/connected", { headers });
    const result = await response.json();
    if (!response.ok || !result.success) throw new Error(result.message);
    if (auth.currentUser?.uid !== user.uid) return;
    caregivers.value = Array.isArray(result.data) ? result.data : [];
    const pendingResponse = await fetch(import.meta.env.VITE_API_URL + "/api/pairing/outgoing", { headers });
    const pendingResult = await pendingResponse.json();
    if (!pendingResponse.ok || !pendingResult.success) throw new Error("Pending requests could not be loaded.");
    if (auth.currentUser?.uid !== user.uid) return;
    pendingRequests.value = (Array.isArray(pendingResult.data) ? pendingResult.data : []).filter(r => !caregivers.value.some(c => c.id === r.elderlyId));
    familyError.value = "";
  } catch (err) {
    familyError.value = err.message || "Unable to load family members.";
  } finally {
    fetchingFamily = false;
  }
}
onMounted(() => {
  fetchFamily();
  familyTimer = setInterval(fetchFamily, 5000);
});
onUnmounted(() => clearInterval(familyTimer));

const settings = ref(
  read("ubatcare-caregiver-settings", {
    notifications: true,
    sound: true,
    followup: true,
    caregiver: true,
  }),
);

watch(
  settings,
  (v) => localStorage.setItem("ubatcare-caregiver-settings", JSON.stringify(v)),
  { deep: true },
);
const modal = ref(""),
  draft = ref({}),
  selected = ref(0),
  photo = ref(""),
  active = ref(null),
  code = ref(""),
  error = ref("");
const router = useRouter();
const route = useRoute();
const submitting = ref(false);
const successMessage = ref("");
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
  error.value = "";
  successMessage.value = "";
  modal.value = "connect";
}
watch(
  () => route.query.connect,
  (value) => {
    if (value !== "true") return;

    connect();

    const query = { ...route.query };
    delete query.connect;
    router.replace({ query });
  },
  { immediate: true },
);

async function submitCode() {
  if (submitting.value) return;

  error.value = "";
  successMessage.value = "";

  if (!/^\d{6}$/.test(code.value.trim())) {
    error.value = "Enter a valid 6-digit pairing code.";
    return;
  }

  submitting.value = true;

  try {
    const user = auth.currentUser;

    if (!user) {
      throw new Error("Please sign in again.");
    }

    const token = await user.getIdToken();

    const response = await fetch(import.meta.env.VITE_API_URL + "/api/pairing/request", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        code: code.value.trim(),
      }),
    });

    const result = await response.json();

    if (!response.ok || !result.success) {
      throw new Error(result.message);
    }

    successMessage.value = "Request sent successfully. Awaiting approval.";
    await fetchFamily();

    code.value = "";
  } catch (err) {
    error.value = err.message || "Failed to send request.";
  } finally {
    submitting.value = false;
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
  const linkedUserId = active.value?.id;
  if (!linkedUserId || disconnecting.value) return;
  disconnecting.value = true;
  disconnectError.value = "";
  try {
    const user = auth.currentUser;
    if (!user) throw new Error("Please sign in again.");
    const token = await user.getIdToken();
    const response = await fetch(import.meta.env.VITE_API_URL + "/api/pairing/disconnect", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ linkedUserId }),
    });
    const result = await response.json();
    if (!response.ok || !result.success) throw new Error(result.message || "Failed to disconnect.");
    if (auth.currentUser?.uid !== user.uid) return;
    caregivers.value = caregivers.value.filter(c => c.id !== linkedUserId);
    pendingRequests.value = pendingRequests.value.filter(r => r.elderlyId !== linkedUserId);
    modal.value = "";
    active.value = null;
    await fetchFamily();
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
const toggles = [
  ["notifications", "Medication status notifications"],
  ["sound", "Notification sound"],
  ["followup", "Overdue medication alerts"],
  ["caregiver", "Family connection notifications"],
];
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
</script>
<template>
  <div class="profile-page uc-profile-content">
    <header class="profile-heading">
      <h1>My Profile</h1>
      <button
        class="icon settings-icon"
        aria-label="Settings"
        @click="modal = 'settings'"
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
      <span class="role">Caregiver Account</span>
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
        <h2>My Family</h2>
        <button
          class="edit-btn"
          type="button"
          aria-label="Add family member"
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
      <p v-if="familyError" class="muted">{{ familyError }}</p>
      <p v-else-if="!caregivers.length && !pendingRequests.length" class="muted">
        No family members connected yet.
      </p>
      <div v-for="r in pendingRequests" :key="'pending-' + r.id" class="caregiver">
        <img :src="elderlyAvatars[r.avatar] || elderlyPfp1" alt="Family member avatar" />
        <div class="grow">
          <strong class="caregiver-name">{{ displayName(r.name) }}</strong>
          <span class="pending">Pending</span>
        </div>
      </div>
      <div v-for="c in caregivers" :key="c.id" class="caregiver">
        <img :src="elderlyAvatars[c.avatar] || elderlyPfp1" alt="Family member avatar" />
        <div class="grow">
          <strong class="caregiver-name">{{ displayName(c.name) }}</strong>
          <span class="connected">Connected</span>
        </div>
        <button class="request-action reject" aria-label="Disconnect family member" @click="active = c; disconnectError = ''; modal = 'disconnect';">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="9" cy="7" r="4" />
            <path d="M2 21v-2a7 7 0 0 1 14 0v2M16 11h6" />
          </svg>
        </button>
      </div>
    </section>
    <button class="danger" @click="modal = 'logout'">Log Out</button>
    <Teleport to=".phone-screen">
      <div v-if="modal" class="uc-overlay" @click.self="!disconnecting && (modal = '')">
        <section class="uc-sheet" role="dialog" aria-modal="true">
          <button class="close" aria-label="Close" :disabled="disconnecting" @click="modal = ''">
            ×
          </button>
          <template v-if="modal === 'photo'"
            ><h2>Choose Profile Picture</h2>
            <p v-if="error">{{ error }}</p>
            <small
              >Uploaded photos are temporary until storage is connected.</small
            >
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
                  key === 'email' ? 'email' : key === 'dob' ? 'date' : 'text'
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
            <h2>Add Family Member</h2>

            <p>
              Ask your family member for their temporary 6-digit pairing code.
            </p>

            <form v-if="!successMessage" @submit.prevent="submitCode">
              <input
                v-model="code"
                inputmode="numeric"
                maxlength="6"
                placeholder="Enter pairing code"
                aria-label="Pairing code"
                :disabled="submitting"
              />

              <p>They must approve your request before you can connect.</p>

              <p v-if="error" role="alert" style="color: #bd4053">
                {{ error }}
              </p>

              <button class="primary" :disabled="submitting">
                {{ submitting ? "Sending..." : "Send Request" }}
              </button>
            </form>

            <template v-else>
              <p style="color: #39734c">
                {{ successMessage }}
              </p>

              <button class="primary" @click="modal = ''">Done</button>
            </template>
          </template>
          <template v-else-if="modal === 'settings'"
            ><h2>Settings</h2>
            <label v-for="[key, label] in toggles" :key="key" class="toggle"
              >{{ label
              }}<input type="checkbox" v-model="settings[key]" /></label
            ><small
              >Preferences saved locally. Notification delivery is not connected
              yet.</small
            ></template
          >
          <template v-else-if="modal === 'disconnect'">
            <h2>Disconnect family member?</h2>
            <p>Remove {{ displayName(active?.name) }} from your family list?</p>
            <p v-if="disconnectError" role="alert" style="color: #bd4053">{{ disconnectError }}</p>
            <button class="danger" @click="remove" :disabled="disconnecting">
              {{ disconnecting ? "Disconnecting..." : "Disconnect" }}
            </button>
            <button class="outline" @click="modal = ''" :disabled="disconnecting">Cancel</button>
          </template>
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
.pending { color: #967019; background: #fff3cd; border-radius: 12px; padding: 3px 8px; width: fit-content; font-size: 11px; }
.caregiver-name { text-transform: capitalize; }
.caregiver img { flex-shrink: 0; }
.request-action { width: 44px; height: 44px; min-width: 44px; padding: 0; border: none; border-radius: 50%; display: flex; align-items: center; justify-content: center; }
.request-action svg { width: 16px; height: 16px; }
.request-action.reject { background: #fce8eb; color: #bd4053; }
</style>
