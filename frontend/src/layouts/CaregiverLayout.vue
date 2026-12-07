<script setup>
import { provide } from "vue";
import CaregiverNavbar from "../components/CaregiverNavbar.vue";
import { createFamily } from "../composables/useFamily";

// One shared family store for all caregiver pages.
provide("family", createFamily());
</script>

<template>
  <div class="caregiver-layout">
    <div class="page-content">
      <router-view />
    </div>
    <CaregiverNavbar />
  </div>
</template>

<style scoped>
.caregiver-layout {
  position: relative;
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
  width: 100%;
  overflow: hidden;
  background: var(--background);
}
.page-content {
  flex: 1;
  min-height: 0;
  height: 0;
  width: 100%;
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-width: none;
}
.page-content::-webkit-scrollbar {
  display: none;
}
</style>
