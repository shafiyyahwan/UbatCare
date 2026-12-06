<script setup>
import { provide, computed } from "vue";
import { useRoute } from "vue-router";
import ElderlyNavbar from "../components/ElderlyNavbar.vue";
import { createMedication } from "../composables/useMedication";

provide("medication", createMedication());

const route = useRoute();

const hideNavbar = computed(() =>
  ["ScanMedicine", "ManualMedicine", "MedicineDetails"].includes(route.name)
);
</script>

<template>
  <div class="elderly-layout">
    <div class="page-content">
      <router-view />
    </div>
    <ElderlyNavbar v-if="!hideNavbar" />
  </div>
</template>

<style scoped>
.elderly-layout {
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
.page-content::-webkit-scrollbar { display: none; }
</style>
