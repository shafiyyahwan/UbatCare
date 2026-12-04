<script setup>
import { ref, computed, watch, onUnmounted } from "vue";
import { onAuthStateChanged } from "firebase/auth";
import { doc, getDoc, updateDoc } from "firebase/firestore";
import { auth, db } from "../../firebase";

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
  phone: "",
  dob: "",
  avatar: 0,
  photo: "",
  pairingCode: "",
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
      };
    }
  } catch (err) {
    console.error("Failed to load profile:", err);
  }
});

onUnmounted(() => unsubscribe());

const caregivers = ref([]);

const settings = ref(
  read("ubatcare-settings", {
    notifications: true,
    sound: true,
    followup: true,
    caregiver: true,
  }),
);

watch(
  caregivers,
  (v) => localStorage.setItem("ubatcare-caregivers", JSON.stringify(v)),
  { deep: true },
);
watch(
  settings,
  (v) => localStorage.setItem("ubatcare-settings", JSON.stringify(v)),
  { deep: true },
);
const modal = ref(""),
  draft = ref({}),
  selected = ref(0),
  photo = ref(""),
  active = ref(null),
  code = ref(""),
  copied = ref(false),
  error = ref("");
const emit = defineEmits(["logout"]);
const avatars = [0, 1, 2, 3, 4];
const avatarLabel = (i) => `Default ${avatars.includes(i) ? i + 1 : 1}`;
const picture = computed(() => profile.value.photo || "");
function openEdit() {
  draft.value = { ...profile.value };
  modal.value = "edit";
}
function openPhoto() {
  selected.value = avatars.includes(profile.value.avatar)
    ? profile.value.avatar
    : 0;
  photo.value = profile.value.photo;
  error.value = "";
  modal.value = "photo";
}
function upload(e) {
  const file = e.target.files?.[0];
  if (!file) return;
  if (
    !["image/jpeg", "image/png", "image/webp"].includes(file.type) ||
    file.size > 1500000
  ) {
    error.value = "Choose a JPG, PNG or WebP under 1.5 MB.";
    return;
  }
  const reader = new FileReader();
  reader.onload = () => {
    photo.value = reader.result;
    error.value = "";
  };
  reader.readAsDataURL(file);
}
function connect() {
  code.value = profile.value.pairingCode || "Not available";
  copied.value = false;
  modal.value = "connect";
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
      phone: draft.value.phone,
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
function savePhoto() {
  profile.value = {
    ...profile.value,
    avatar: selected.value,
    photo: photo.value,
  };
  modal.value = "";
}
function remove() {
  caregivers.value = caregivers.value.filter((c) => c.id !== active.value.id);
  modal.value = "";
}
const fields = [
  ["name", "Name"],
  ["email", "Email address"],
  ["phone", "Phone number"],
  ["dob", "Date of birth"],
];
const toggles = [
  ["notifications", "Medication notifications"],
  ["sound", "Reminder sound"],
  ["followup", "Follow-up reminders"],
  ["caregiver", "Caregiver notifications"],
];
</script>
<template>
  <div class="profile-page">
    <header class="top">
      <h1>My Profile</h1>
      <button class="icon" aria-label="Settings" @click="modal = 'settings'">
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
        >
          <path
            d="M10 3h4l1 3 3 1 3 3-2 2 2 2-3 3-3 1-1 3h-4l-1-3-3-1-3-3 2-2-2-2 3-3 3-1z"
          />
          <circle cx="12" cy="12" r="3" />
        </svg>
      </button>
    </header>
    <section class="hero">
      <button
        class="portrait"
        aria-label="Change profile picture"
        @click="openPhoto"
      >
        <img v-if="picture" :src="picture" alt="Profile picture" /><span
          v-else
          class="avatar-placeholder"
          >{{ avatarLabel(profile.avatar) }}</span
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
      <h2>{{ profile.name }}</h2>
      <span class="role">Elderly Account</span
      ><button class="outline" @click="openEdit">Edit Profile</button>
    </section>
    <section class="card">
      <h2>Personal Information</h2>
      <div v-for="[key, label] in fields" :key="key" class="field">
        <small>{{ label }}</small
        ><strong>{{ profile[key] || "Not provided" }}</strong>
      </div>
    </section>
    <section class="card">
      <div class="top"><h2>My Caregivers</h2></div>
      <button class="primary" @click="connect">+ Connect Caregiver</button>
      <p v-if="!caregivers.length" class="muted">
        No caregivers connected yet.
      </p>
      <div v-for="c in caregivers" :key="c.id" class="caregiver">
        <span class="caregiver-placeholder">{{ c.name.charAt(0) }}</span>
        <div class="grow">
          <strong>{{ c.name }}</strong
          ><small>{{ c.relationship }}</small
          ><span class="connected">Connected</span>
        </div>
        <button
          class="icon"
          aria-label="Manage caregiver"
          @click="
            active = c;
            modal = 'caregiver';
          "
        >
          ⋮
        </button>
      </div>
    </section>
    <button class="danger" @click="modal = 'logout'">Log Out</button>
    <Teleport to=".phone-screen">
      <div v-if="modal" class="uc-overlay" @click.self="modal = ''">
        <section class="uc-sheet" role="dialog" aria-modal="true">
          <button class="close" aria-label="Close" @click="modal = ''">
            ×
          </button>
          <template v-if="modal === 'photo'"
            ><h2>Choose Profile Picture</h2>
            <label class="upload"
              >Upload Photo<input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                @change="upload"
            /></label>
            <p v-if="error">{{ error }}</p>
            <img
              v-if="photo"
              class="preview"
              :src="photo"
              alt="Selected photo"
            />
            <h3>Choose an Avatar</h3>
            <div class="avatars">
              <button
                v-for="(_, i) in avatars"
                :key="i"
                :class="{ chosen: !photo && selected === i }"
                :aria-label="avatarLabel(i)"
                @click="
                  selected = i;
                  photo = '';
                "
              >
                <span class="avatar-placeholder">{{ avatarLabel(i) }}</span>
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
          <template v-else-if="modal === 'connect'"
            ><h2>Connect a Caregiver</h2>
            <p>
              Share this code with your caregiver. They enter it in their app
              and you approve the request.
            </p>
            <div class="pair">
              <small>Your pairing code</small><strong>{{ code }}</strong>
            </div>
            <button class="primary" @click="copy">
              {{ copied ? "Copied!" : "Copy Code" }}</button
            ><small
              >Demo only — real connections require backend integration.</small
            ></template
          >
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
          <template v-else-if="modal === 'caregiver'"
            ><h2>{{ active.name }}</h2>
            <p>{{ active.relationship }} · Connected</p>
            <button class="danger" @click="modal = 'disconnect'">
              Disconnect Caregiver
            </button></template
          >
          <template v-else-if="modal === 'disconnect'"
            ><h2>Disconnect caregiver?</h2>
            <p>Remove {{ active.name }} from your caregiver list?</p>
            <button class="danger" @click="remove">Disconnect</button
            ><button class="outline" @click="modal = ''">
              Cancel
            </button></template
          >
          <template v-else-if="modal === 'logout'"
            ><h2>Log out?</h2>
            <button
              class="danger"
              @click="
                modal = '';
                emit('logout');
              "
            >
              Log Out</button
            ><button class="outline" @click="modal = ''">
              Cancel
            </button></template
          >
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
  font-family: inherit;
  color: var(--ink);
  box-sizing: border-box;
}
.profile-page {
  max-width: 430px;
  margin: auto;
  padding: 18px 16px 100px;
  background: #faf8fd;
  min-height: 100%;
}
.top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
h1 {
  font-size: 22px;
  margin: 0;
}
h2 {
  font-size: 17px;
  margin: 0 0 12px;
}
h3 {
  font-size: 15px;
}
.hero {
  text-align: center;
  background: #e8ddf8;
  border-radius: 22px;
  padding: 24px 16px;
  margin: 18px 0;
}
.hero h2 {
  font-size: 22px;
  margin: 12px 0 6px;
}
.portrait {
  position: relative;
  width: 108px;
  height: 108px;
  padding: 0;
  border: 3px solid white;
  border-radius: 50%;
  background: white;
}
.portrait img {
  width: 100%;
  height: 100%;
  border-radius: 50%;
  object-fit: cover;
}
.camera {
  position: absolute;
  bottom: 0;
  right: -5px;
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
  margin: 0 auto 14px;
  background: #f5effc;
  border-radius: 20px;
  padding: 5px 12px;
  font-size: 12px;
  color: #76519f;
}
.card {
  background: white;
  border-radius: 18px;
  padding: 16px;
  margin-bottom: 16px;
  box-shadow: 0 3px 12px #513c7010;
}
.field {
  display: grid;
  gap: 4px;
  padding: 11px 0;
  border-bottom: 1px solid #eee9f4;
}
.field:last-child {
  border: 0;
}
small,
.muted {
  color: #776b86;
  font-size: 12px;
}
strong {
  font-size: 14px;
  overflow-wrap: anywhere;
}
.caregiver {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 0;
  border-bottom: 1px solid #eee9f4;
}
.caregiver:last-child {
  border: 0;
}
.caregiver img {
  width: 48px;
  height: 48px;
  border-radius: 50%;
}
.grow {
  flex: 1;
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
button {
  font: inherit;
  cursor: pointer;
}
.icon {
  border: 0;
  background: transparent;
  color: var(--purple);
  font-size: 25px;
  padding: 8px;
  min-width: 44px;
  min-height: 44px;
}
.primary,
.outline,
.danger {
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
}
.danger {
  background: white;
  color: #bd4053;
  border: 1px solid #e6a6ae;
  width: 100%;
}
.uc-overlay {
  position: absolute;
  inset: 0;
  background: #241a3b66;
  z-index: 1000;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}
.uc-sheet {
  position: relative;
  background: white;
  border-radius: 24px 24px 0 0;
  padding: 26px 20px;
  max-width: 430px;
  width: 100%;
  max-height: 90%;
  overflow: auto;
  display: grid;
  gap: 14px;
}
.uc-sheet h2 {
  padding-right: 30px;
  font-size: 20px;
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
.uc-sheet p {
  font-size: 14px;
  line-height: 1.6;
  margin: 0;
}
.uc-sheet form {
  display: grid;
  gap: 14px;
}
.uc-sheet label {
  display: grid;
  gap: 6px;
  font-size: 14px;
  font-weight: 600;
}
.uc-sheet input:not([type="checkbox"]) {
  box-sizing: border-box;
  width: 100%;
  border: 1px solid #ddd4e8;
  border-radius: 10px;
  padding: 12px;
  font: inherit;
  background: #faf8fd;
  color: #30233f;
}
.upload {
  background: #f4eefb;
  padding: 14px;
  border-radius: 12px;
}
.avatars {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
}
.avatars button {
  padding: 3px;
  border: 2px solid transparent;
  border-radius: 15px;
  background: transparent;
}
.avatars button.chosen {
  border-color: var(--purple);
}
.avatars img {
  width: 100%;
  display: block;
  border-radius: 12px;
}
.preview {
  width: 80px;
  height: 80px;
  object-fit: cover;
  border-radius: 50%;
  margin: auto;
}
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
.uc-sheet .toggle {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid #eee9f4;
}
.toggle input {
  accent-color: var(--purple);
  width: 22px;
  height: 22px;
}

.profile-page {
  position: relative;
  max-width: none;
  width: 100%;
  margin: 0;
  padding: 0 0 24px;
  background: transparent;
  min-height: 0;
  border: 0;
  border-radius: 0;
  box-shadow: none;
}
.profile-page > .top {
  margin-bottom: 16px;
}
.hero {
  margin-top: 0;
}
.uc-overlay {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  overflow: hidden;
  box-sizing: border-box;
}
.uc-sheet {
  max-width: 100%;
  width: 100%;
  max-height: 85%;
  box-sizing: border-box;
  overscroll-behavior: contain;
}
.avatar-placeholder,
.caregiver-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  background: #e8ddf8;
  color: #76519f;
  border-radius: 50%;
  font-size: 12px;
  font-weight: 600;
  text-align: center;
  aspect-ratio: 1;
  width: 100%;
}
.caregiver-placeholder {
  width: 48px;
  flex: 0 0 48px;
  font-size: 18px;
}
.avatars {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.avatars button {
  min-width: 0;
}
.avatars button.chosen {
  background: #f4eefb;
}
.portrait .avatar-placeholder {
  height: 100%;
}
.uc-sheet input::placeholder {
  color: #8a8195;
  opacity: 1;
  font-weight: 400;
}
.uc-sheet input:not([type="checkbox"]) {
  font-family: inherit;
  font-size: 14px;
  font-weight: 400;
  min-width: 0;
}
.upload input {
  font-size: 12px !important;
}
.profile-page,
.uc-sheet {
  font-family: "Poppins", sans-serif;
  color: var(--text);
  font-size: 14px;
}

.profile-page h1 {
  font-size: 22px;
  font-weight: 700;
}

.profile-page h2 {
  font-size: 17px;
  font-weight: 600;
}

.profile-page button,
.uc-sheet button,
.uc-sheet input {
  font-family: inherit;
}

.profile-page small {
  color: var(--muted);
}
</style>
