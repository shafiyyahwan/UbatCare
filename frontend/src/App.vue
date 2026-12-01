<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { RouterView } from 'vue-router'

const currentTime = ref('')
let timer

function updateTime() {
  currentTime.value = new Date().toLocaleTimeString('en-GB', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}

onMounted(() => {
  updateTime()
  timer = setInterval(updateTime, 1000)
})

onUnmounted(() => {
  clearInterval(timer)
})
</script>

<template>
  <div class="app-wrapper">
    <div class="phone-frame">

      <!-- Physical buttons -->
      <div class="volume-up"></div>
      <div class="volume-down"></div>
      <div class="power-button"></div>

      <div class="phone-screen">

        <!-- Dynamic Island -->
        <div class="dynamic-island"></div>

        <!-- Status bar -->
        <div class="status-bar">

          <!-- Actual device time -->
          <span class="status-time">
            {{ currentTime }}
          </span>

          <div class="status-icons">

            <!-- Cellular signal -->
            <svg
              width="18"
              height="16"
              viewBox="0 0 18 16"
              fill="currentColor"
            >
              <rect x="0" y="11" width="3" height="5" rx="1" />
              <rect x="5" y="8" width="3" height="8" rx="1" />
              <rect x="10" y="4" width="3" height="12" rx="1" />
              <rect x="15" y="0" width="3" height="16" rx="1" />
            </svg>

            <!-- Wi-Fi -->
            <svg
              width="17"
              height="17"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.8"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M2 8.5 Q12 0 22 8.5" />
              <path d="M5.5 12.5 Q12 7 18.5 12.5" />
              <path d="M9 16.5 Q12 14 15 16.5" />
              <circle
                cx="12"
                cy="20"
                r="1.5"
                fill="currentColor"
                stroke="none"
              />
            </svg>

            <!-- Battery -->
            <svg
              width="25"
              height="16"
              viewBox="0 0 26 16"
              fill="none"
            >
              <rect
                x="1"
                y="2"
                width="21"
                height="12"
                rx="3"
                stroke="currentColor"
                stroke-width="1.5"
              />

              <rect
                x="3.5"
                y="4.5"
                width="16"
                height="7"
                rx="1"
                fill="currentColor"
              />

              <rect
                x="23.5"
                y="5.5"
                width="2"
                height="5"
                rx="1"
                fill="currentColor"
              />
            </svg>

          </div>
        </div>

        <!-- Application content -->
        <main class="screen-content">
          <RouterView />
        </main>

        <!-- Home indicator -->
        <div class="home-indicator"></div>

      </div>
    </div>
  </div>
</template>