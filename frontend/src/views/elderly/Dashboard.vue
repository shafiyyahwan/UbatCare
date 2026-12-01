<script setup>
import { computed, ref, onMounted, onUnmounted } from 'vue'
import elderlyWoman from '../../assets/elderly-woman.png'

const user = {
  name: 'Aisyah',
}

/* ---------- Date and greeting ---------- */

const now = ref(new Date())
let timer

onMounted(() => {
  timer = setInterval(() => {
    now.value = new Date()
  }, 1000)
})

onUnmounted(() => clearInterval(timer))

const greeting = computed(() => {
  const hour = now.value.getHours()

  if (hour < 12) return 'Good morning'
  if (hour < 18) return 'Good afternoon'
  return 'Good evening'
})

const currentDate = computed(() =>
  now.value.toLocaleDateString('en-GB', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })
)

/* ---------- Mock medication data ---------- */

const meds = ref([
  {
    id: 1,
    name: 'Metformin',
    dosage: '500 mg',
    time: '08:00',
    period: 'Morning',
    taken: true,
  },
  {
    id: 2,
    name: 'Amlodipine',
    dosage: '5 mg',
    time: '13:00',
    period: 'Afternoon',
    taken: true,
  },
  {
    id: 3,
    name: 'Atorvastatin',
    dosage: '10 mg',
    time: '20:00',
    period: 'Night',
    taken: false,
  },
  {
    id: 4,
    name: 'Vitamin D',
    dosage: '1 tablet',
    time: '20:00',
    period: 'Night',
    taken: false,
  },
])

/* ---------- Medication progress ---------- */

const totalCount = computed(() => meds.value.length)

const takenCount = computed(() =>
  meds.value.filter(med => med.taken).length
)

const remainingCount = computed(() =>
  totalCount.value - takenCount.value
)

const progressPercent = computed(() =>
  totalCount.value
    ? Math.round(takenCount.value / totalCount.value * 100)
    : 0
)

const circumference = 2 * Math.PI * 50

const dashOffset = computed(() =>
  circumference * (1 - progressPercent.value / 100)
)

const nextMedication = computed(() =>
  [...meds.value]
    .filter(med => !med.taken)
    .sort((a, b) => a.time.localeCompare(b.time))[0]
)

/* ---------- Helpers ---------- */

function formatTime(time) {
  const [hour, minute] = time.split(':').map(Number)
  const period = hour >= 12 ? 'PM' : 'AM'

  return `${hour % 12 || 12}:${String(minute).padStart(2, '0')} ${period}`
}

function markTaken(id) {
  const med = meds.value.find(item => item.id === id)

  if (med) {
    med.taken = true
  }
}

/* ---------- Navigation ---------- */

const activeTab = ref('home')

const navItems = [
  { id: 'home', label: 'Home' },
  { id: 'medicines', label: 'Medicines' },
  { id: 'history', label: 'History' },
  { id: 'profile', label: 'Profile' },
]
</script>

<template>
  <div class="dashboard">

    <!-- Scrollable content -->
    <main class="dash-scroll">

      <!-- HOME TAB -->
      <template v-if="activeTab === 'home'">

        <!-- Header -->
        <header class="header">
          <div>
            <p class="date">{{ currentDate }}</p>
            <h1>{{ greeting }},</h1>
            <h1 class="user-name">{{ user.name }}!</h1>
          </div>

          <button
            class="avatar"
            aria-label="View profile"
            @click="activeTab = 'profile'"
          >
            {{ user.name.charAt(0) }}
          </button>
        </header>

        <!-- Illustrated reminder banner -->
        <section class="reminder-banner">
          <div class="reminder-text">
            <h2>Don't forget to take your medication!</h2>
            <p>Stay on schedule for better health.</p>
          </div>

          <img
            :src="elderlyWoman"
            alt="Elderly woman holding medication and water"
            class="reminder-image"
          />
        </section>

        <!-- Next medication -->
        <section class="next-card">
          <div class="next-heading">
            <svg
              width="21"
              height="21"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
            >
              <circle cx="12" cy="12" r="9" />
              <path d="M12 7v5l3 3" />
            </svg>

            <h2>Next Medication</h2>
          </div>

          <div v-if="nextMedication" class="next-body">
            <p class="scheduled-label">Scheduled time</p>

            <h3 class="next-time">
              {{ formatTime(nextMedication.time) }}
            </h3>

            <div class="next-medication">
              <div class="pill-icon">
                <svg
                  width="28"
                  height="28"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                >
                  <path d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z" />
                  <path d="m8.5 8.5 7 7" />
                </svg>
              </div>

              <div>
                <h3>{{ nextMedication.name }}</h3>
                <p>{{ nextMedication.dosage }}</p>
              </div>
            </div>

            <button
              class="mark-taken-btn"
              @click="markTaken(nextMedication.id)"
            >
              <svg
                width="22"
                height="22"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.5"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <circle cx="12" cy="12" r="9" />
                <path d="m8 12 3 3 5-6" />
              </svg>

              Mark as Taken
            </button>
          </div>

          <div v-else class="next-body completed">
            <svg
              width="48"
              height="48"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#258647"
              stroke-width="2"
              stroke-linecap="round"
            >
              <circle cx="12" cy="12" r="9" />
              <path d="m8 12 3 3 5-6" />
            </svg>

            <h3>All done!</h3>
            <p>All scheduled medications are recorded as taken.</p>
          </div>
        </section>

        <!-- Today's progress -->
        <section class="progress-card">
          <h2>Today's Progress</h2>

          <div class="progress-content">

            <div class="progress-chart">
              <svg viewBox="0 0 120 120">

                <!-- Background ring -->
                <circle
                  cx="60"
                  cy="60"
                  r="50"
                  fill="none"
                  stroke="#e8ddf8"
                  stroke-width="11"
                />

                <!-- Dynamic progress ring -->
                <circle
                  v-if="takenCount > 0"
                  class="progress-ring"
                  cx="60"
                  cy="60"
                  r="50"
                  fill="none"
                  stroke="#8b5cc7"
                  stroke-width="11"
                  stroke-linecap="round"
                  :stroke-dasharray="circumference"
                  :stroke-dashoffset="dashOffset"
                  transform="rotate(-90 60 60)"
                />

                <text
                  x="60"
                  y="58"
                  text-anchor="middle"
                  class="chart-number"
                >
                  {{ takenCount }}/{{ totalCount }}
                </text>

                <text
                  x="60"
                  y="76"
                  text-anchor="middle"
                  class="chart-label"
                >
                  Taken
                </text>

              </svg>
            </div>

            <div class="progress-info">
              <div class="progress-stat">
                <span class="stat-dot taken-dot"></span>
                <div>
                  <strong>{{ takenCount }}</strong>
                  <p>Taken</p>
                </div>
              </div>

              <div class="progress-stat">
                <span class="stat-dot remaining-dot"></span>
                <div>
                  <strong>{{ remainingCount }}</strong>
                  <p>Remaining</p>
                </div>
              </div>
            </div>

          </div>

          <p class="progress-message">
            {{ progressPercent }}% of today's schedule completed
          </p>
        </section>

      </template>

      <!-- MEDICATION SCHEDULE -->
      <section
        v-if="activeTab === 'home' || activeTab === 'medicines'"
        class="schedule"
      >
        <div class="section-head">
          <h2>
            {{ activeTab === 'home'
              ? "Today's Schedule"
              : 'My Medicines' }}
          </h2>

          <button
            v-if="activeTab === 'home'"
            class="see-all"
            @click="activeTab = 'medicines'"
          >
            View all
          </button>
        </div>

        <div class="med-list">
          <article
            v-for="med in meds"
            :key="med.id"
            class="med-card"
          >
            <div
              class="med-icon"
              :class="{ 'med-icon-taken': med.taken }"
            >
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
                <template v-if="med.taken">
                  <circle cx="12" cy="12" r="9" />
                  <path d="m8 12 3 3 5-6" />
                </template>

                <template v-else>
                  <path d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z" />
                  <path d="m8.5 8.5 7 7" />
                </template>
              </svg>
            </div>

            <div class="med-details">
              <h3>{{ med.name }}</h3>
              <p>{{ med.dosage }}</p>
              <p class="med-time">
                {{ formatTime(med.time) }}
              </p>
            </div>

            <span
              class="status"
              :class="med.taken ? 'status-taken' : 'status-pending'"
            >
              {{ med.taken ? 'Taken' : 'Pending' }}
            </span>
          </article>
        </div>
      </section>

      <!-- HISTORY TAB -->
      <section v-if="activeTab === 'history'" class="tab-page">
        <h1>Medication History</h1>
        <p class="page-description">Today's recorded medications.</p>

        <div class="med-list">
          <article
            v-for="med in meds.filter(item => item.taken)"
            :key="med.id"
            class="med-card"
          >
            <div class="med-details">
              <h3>{{ med.name }}</h3>
              <p>{{ med.dosage }}</p>
              <p>Scheduled: {{ formatTime(med.time) }}</p>
            </div>

            <span class="status status-taken">Taken</span>
          </article>
        </div>
      </section>

      <!-- PROFILE TAB -->
      <section v-if="activeTab === 'profile'" class="tab-page">
        <h1>My Profile</h1>

        <div class="profile-card">
          <div class="profile-avatar">
            {{ user.name.charAt(0) }}
          </div>

          <h2>{{ user.name }}</h2>
          <p>Elderly Account</p>
        </div>

        <div class="profile-card">
          <h2>My Caregiver</h2>
          <p>No caregiver connected yet.</p>
        </div>
      </section>

    </main>

    <!-- Fixed bottom navigation -->
    <nav class="bottom-nav" aria-label="Main navigation">
      <button
        v-for="item in navItems"
        :key="item.id"
        type="button"
        class="nav-item"
        :class="{ active: activeTab === item.id }"
        :aria-current="activeTab === item.id ? 'page' : undefined"
        @click="activeTab = item.id"
      >
        <div class="nav-icon">

          <svg
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          >

            <!-- Home -->
            <template v-if="item.id === 'home'">
              <path d="m3 10 9-7 9 7" />
              <path d="M5 9v12h14V9" />
              <path d="M9 21v-7h6v7" />
            </template>

            <!-- Medicines -->
            <template v-else-if="item.id === 'medicines'">
              <path d="m10.5 20.5 10-10a5 5 0 0 0-7-7l-10 10a5 5 0 0 0 7 7Z" />
              <path d="m8.5 8.5 7 7" />
            </template>

            <!-- History -->
            <template v-else-if="item.id === 'history'">
              <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
              <path d="M3 3v5h5" />
              <path d="M12 7v5l3 2" />
            </template>

            <!-- Profile -->
            <template v-else>
              <circle cx="12" cy="8" r="4" />
              <path d="M4 21v-2a8 8 0 0 1 16 0v2" />
            </template>

          </svg>

        </div>

        <span>{{ item.label }}</span>
      </button>
    </nav>

  </div>
</template>

<style scoped>
/* ---------- Layout ---------- */

.dashboard {
  height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--background);
}

.dash-scroll {
  flex: 1;
  min-height: 0;
  padding: 16px;
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-width: none;
  overscroll-behavior: contain;
}

.dash-scroll::-webkit-scrollbar {
  display: none;
}

/* ---------- Header ---------- */

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18px;
}

.date {
  margin: 0 0 7px;
  font-size: 11px;
  color: var(--muted);
}

.header h1 {
  margin: 0;
  font-size: 22px;
  line-height: 1.35;
  font-weight: 600;
  color: var(--text);
}

.header .user-name {
  font-size: 25px;
  font-weight: 700;
  color: var(--primary-dark);
}

.avatar {
  width: 46px;
  height: 46px;
  flex-shrink: 0;
  border: none;
  border-radius: 50%;
  background: var(--lavender);
  color: var(--primary-dark);
  font-size: 20px;
  font-weight: 600;
  cursor: pointer;
}

/* ---------- Reminder banner ---------- */

.reminder-banner {
  position: relative;
  display: flex;
  align-items: center;
  min-height: 125px;
  padding: 18px;
  margin-bottom: 18px;
  overflow: hidden;
  border-radius: 20px;
  background: #e8ddf8;
}

.reminder-text {
  position: relative;
  width: 55%;
  z-index: 1;
}

.reminder-text h2 {
  margin: 0 0 8px;
  font-size: 16px;
  line-height: 1.5;
  font-weight: 700;
  color: var(--primary-dark);
}

.reminder-text p {
  margin: 0;
  font-size: 11px;
  line-height: 1.6;
  color: #75628e;
}

.reminder-image {
  position: absolute;
  right:5px;
  bottom: -8px;
  width: 49%;
  height: 95%;
  object-fit: cover;
  object-position: bottom center;
}

/* ---------- Next medication ---------- */

.next-card {
  padding: 14px;
  margin-bottom: 16px;
  border-radius: 22px;
  background: var(--primary);
  box-shadow: 0 6px 18px rgba(139, 92, 199, 0.15);
}

.next-heading {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 2px 3px 12px;
  color: white;
}

.next-heading h2 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
}

.next-body {
  padding: 18px;
  border-radius: 16px;
  background: white;
}

.scheduled-label {
  margin: 0;
  text-align: center;
  font-size: 12px;
  color: var(--muted);
}

.next-time {
  margin: 4px 0 18px;
  text-align: center;
  font-size: 30px;
  font-weight: 700;
  color: var(--text);
}

.next-medication {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 18px;
}

.pill-icon {
  width: 48px;
  height: 48px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 14px;
  background: var(--lavender);
  color: var(--primary-dark);
}

.next-medication h3 {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  color: var(--text);
}

.next-medication p {
  margin: 3px 0 0;
  font-size: 13px;
  color: var(--muted);
}

.mark-taken-btn {
  width: 100%;
  min-height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 12px;
  border: none;
  border-radius: 12px;
  background: #258647;
  color: white;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: 0.2s ease;
}

.mark-taken-btn:hover {
  background: #1e703b;
}

.mark-taken-btn:active {
  transform: scale(0.98);
}

.completed {
  text-align: center;
}

.completed h3 {
  margin: 8px 0;
  color: #258647;
}

.completed p {
  font-size: 13px;
  color: var(--muted);
}

/* ---------- Today's progress ---------- */

.progress-card {
  padding: 18px;
  margin-bottom: 20px;
  border: 1px solid var(--border);
  border-radius: 20px;
  background: white;
}

.progress-card h2 {
  margin: 0 0 16px;
  font-size: 17px;
  font-weight: 600;
  color: var(--text);
}

.progress-content {
  display: flex;
  align-items: center;
  justify-content: space-around;
  gap: 16px;
}

.progress-chart {
  width: 125px;
  height: 125px;
  flex-shrink: 0;
}

.progress-chart svg {
  width: 100%;
  height: 100%;
}

.progress-ring {
  transition: stroke-dashoffset 0.6s ease;
}

.chart-number {
  font-family: inherit;
  font-size: 25px;
  font-weight: 700;
  fill: var(--text);
}

.chart-label {
  font-family: inherit;
  font-size: 11px;
  fill: var(--muted);
}

.progress-info {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.progress-stat {
  display: flex;
  align-items: center;
  gap: 10px;
}

.stat-dot {
  width: 11px;
  height: 11px;
  flex-shrink: 0;
  border-radius: 50%;
}

.taken-dot {
  background: var(--primary);
}

.remaining-dot {
  background: var(--lavender);
}

.progress-stat strong {
  font-size: 20px;
  line-height: 1;
  color: var(--text);
}

.progress-stat p {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--muted);
}

.progress-message {
  margin: 16px 0 0;
  padding-top: 12px;
  border-top: 1px solid var(--lavender);
  text-align: center;
  font-size: 11px;
  color: var(--muted);
}

/* ---------- Medication schedule ---------- */

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 12px;
}

.section-head h2 {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  color: var(--text);
}

.see-all {
  padding: 8px 0;
  border: none;
  background: transparent;
  color: var(--primary-dark);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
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

.med-icon-taken {
  background: #e5f6e9;
  color: #258647;
}

.med-details {
  flex: 1;
  min-width: 0;
}

.med-details h3 {
  margin: 0;
  overflow-wrap: anywhere;
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
}

.med-details p {
  margin: 3px 0 0;
  font-size: 12px;
  color: var(--muted);
}

.med-details .med-time {
  color: var(--primary-dark);
  font-weight: 500;
}

.status {
  flex-shrink: 0;
  padding: 7px 10px;
  border-radius: 8px;
  font-size: 10px;
  font-weight: 600;
}

.status-taken {
  background: #e5f6e9;
  color: #258647;
}

.status-pending {
  background: #fff2d9;
  color: #986300;
}

/* ---------- Other tabs ---------- */

.tab-page h1 {
  margin: 0 0 10px;
  font-size: 23px;
  color: var(--text);
}

.page-description {
  margin-bottom: 20px;
  font-size: 13px;
  color: var(--muted);
}

.profile-card {
  margin-bottom: 16px;
  padding: 22px;
  border: 1px solid var(--border);
  border-radius: 20px;
  background: white;
  text-align: center;
}

.profile-avatar {
  width: 75px;
  height: 75px;
  margin: 0 auto 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--lavender);
  color: var(--primary-dark);
  font-size: 30px;
  font-weight: 600;
}

.profile-card h2 {
  margin: 0;
  font-size: 18px;
}

.profile-card p {
  margin: 6px 0 0;
  font-size: 13px;
  color: var(--muted);
}

/* ---------- Fixed bottom navbar ---------- */

.bottom-nav {
  flex-shrink: 0;
  display: flex;
  justify-content: space-around;
  gap: 2px;
  padding: 8px 6px;
  background: white;
  border-top: 1px solid var(--border);
  box-shadow: 0 -4px 18px rgba(112, 66, 173, 0.05);
}

.nav-item {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 4px 0;
  border: none;
  background: transparent;
  color: var(--muted);
  font-size: 10px;
  font-weight: 500;
  cursor: pointer;
}

.nav-icon {
  width: 48px;
  height: 35px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  transition: 0.2s ease;
}

.nav-item.active {
  color: var(--primary-dark);
  font-weight: 600;
}

.nav-item.active .nav-icon {
  background: var(--lavender);
}

/* ---------- Accessibility ---------- */

button:focus-visible {
  outline: 3px solid var(--primary-dark);
  outline-offset: 3px;
}

@media (prefers-reduced-motion: reduce) {
  * {
    transition: none !important;
  }
}
</style>