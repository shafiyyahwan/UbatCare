import { ref, reactive, inject } from "vue";

export function createMedication() {
  const meds = ref([]);
  const intake = reactive({});

  function addMedicine(med) {
    meds.value.push(med);
  }

  function updateMedicine(updated) {
    const index = meds.value.findIndex(
      (med) => med.id === updated.id
    );

    if (index !== -1) {
      meds.value[index] = updated;
    }
  }

  function removeMedicine(id) {
    meds.value = meds.value.filter(
      (med) => med.id !== id
    );
  }

  return {
    meds,
    intake,
    addMedicine,
    updateMedicine,
    removeMedicine,
  };
}

export function useMedication() {
  return inject("medication");
}