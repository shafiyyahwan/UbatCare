<script setup>
import { useFamily } from "../composables/useFamily";
import { displayName } from "../utils/format";

const { familyMembers, selectedPatientId, selectPatient, patientInitial } =
  useFamily();


</script>

<template>
  <section class="family-section">
    <h2>Family Member</h2>

    <p v-if="!familyMembers.length" class="empty">
      No family members connected yet.
    </p>

    <div v-else class="pill-row" role="tablist" aria-label="Select family member">
      <button
        v-for="patient in familyMembers"
        :key="patient.id"
        type="button"
        role="tab"
        class="patient-pill"
        :class="{
          active: patient.id === selectedPatientId,
          pending: patient.status === 'pending',
        }"
        :aria-selected="patient.id === selectedPatientId"
        :disabled="patient.status === 'pending'"
        @click="selectPatient(patient.id)"
      >
        <span class="pill-avatar">{{ patientInitial(patient) }}</span>
        {{ displayName(patient.name) }}

        <span v-if="patient.status === 'pending'" class="pending-tag">
          Awaiting approval
        </span>
      </button>
    </div>
  </section>
</template>

<style scoped>
.family-section {
  margin-bottom: 18px;
}

.family-section h2 {
  margin: 0 0 8px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
}

.pill-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.patient-pill {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px 8px 8px;
  border: 1.5px solid var(--border);
  border-radius: 999px;
  background: white;
  color: var(--text);
  font: inherit;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

.patient-pill.active {
  border-color: var(--primary);
  background: var(--lavender);
  color: var(--primary-dark);
}

.patient-pill.pending {
  opacity: 0.6;
  cursor: not-allowed;
}

.pill-avatar {
  width: 30px;
  height: 30px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: var(--lavender);
  color: var(--primary-dark);
  font-size: 13px;
  font-weight: 700;
}

.patient-pill.active .pill-avatar {
  background: var(--primary);
  color: white;
}

.pending-tag {
  font-size: 10px;
  font-weight: 600;
  color: #986300;
  background: #fff2d9;
  border-radius: 7px;
  padding: 3px 7px;
}

.empty {
  font-size: 13px;
  color: var(--muted);
}
</style>
