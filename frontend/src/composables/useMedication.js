import { ref, reactive, inject, onScopeDispose } from "vue";
import { onAuthStateChanged } from "firebase/auth";
import {
  collection,
  doc,
  query,
  where,
  onSnapshot,
  addDoc,
  updateDoc,
  setDoc,
  deleteDoc,
  serverTimestamp,
} from "firebase/firestore";

import { auth, db } from "../firebase";

export function createMedication() {
  const meds = ref([]);
  const intake = reactive({});
  const doseLogs = ref([]);
  const loading = ref(true);
  const error = ref("");
  const intakeLoading = ref(true);
  const intakeError = ref("");

  let unsubscribe = null;
  let unsubscribeIntake = null;

  const unsubscribeAuth = onAuthStateChanged(auth, (user) => {
    unsubscribe?.();
    unsubscribeIntake?.();

    meds.value = [];
    doseLogs.value = [];

    Object.keys(intake).forEach((key) => delete intake[key]);

    error.value = "";
    intakeError.value = "";
    loading.value = !!user;
    intakeLoading.value = !!user;

    if (!user) return;

    // Fetch medicines
    const q = query(
      collection(db, "medications"),
      where("elderlyId", "==", user.uid)
    );

    unsubscribe = onSnapshot(
      q,
      (snapshot) => {
        if (auth.currentUser?.uid !== user.uid) return;

        meds.value = snapshot.docs
          .map((item) => ({
            ...item.data(),
            id: item.id,
          }))
          .filter((med) => med.active !== false);

        loading.value = false;
        error.value = "";
      },
      (err) => {
        error.value = err.message;
        loading.value = false;
      }
    );

    // Fetch medication intake history
    const intakeQuery = query(
      collection(db, "dose_logs"),
      where("elderlyId", "==", user.uid)
    );

    unsubscribeIntake = onSnapshot(
      intakeQuery,
      (snapshot) => {
        if (auth.currentUser?.uid !== user.uid) return;

        doseLogs.value = snapshot.docs.map((item) => ({
          ...item.data(),
          id: item.id,
        }));

        Object.keys(intake).forEach((key) => delete intake[key]);

        doseLogs.value.forEach((log) => {
          const key =
            `${log.medicationId}|${log.date}|${log.scheduledTime}`;

          intake[key] = {
            ...log,
            taken: ["taken", "taken_late"].includes(log.status),
          };
        });

        intakeLoading.value = false;
        intakeError.value = "";
      },
      (err) => {
        intakeError.value = err.message;
        intakeLoading.value = false;
      }
    );
  });

  // Add medicine
  async function addMedicine(med) {
    const user = auth.currentUser;

    if (!user) throw new Error("User not logged in.");

    const { id, ...data } = med;

    return await addDoc(collection(db, "medications"), {
      ...data,
      elderlyId: user.uid,
      active: true,
      createdAt: serverTimestamp(),
      updatedAt: serverTimestamp(),
    });
  }

  // Update medicine
  async function updateMedicine(updated) {
    const { id, elderlyId, createdAt, ...data } = updated;

    await updateDoc(doc(db, "medications", String(id)), {
      ...data,
      updatedAt: serverTimestamp(),
    });
  }

  // Remove medicine
  async function removeMedicine(id) {
    await updateDoc(doc(db, "medications", String(id)), {
      active: false,
      remindersEnabled: false,
      updatedAt: serverTimestamp(),
    });
  }

  // Unique ID for each scheduled dose
  function getLogId(uid, medicationId, date, time) {
    return `${uid}_${medicationId}_${date}_${time.replace(":", "")}`;
  }

  // Record medication intake
  async function recordIntake(med, date, status) {
    const user = auth.currentUser;

    if (!user) throw new Error("User not logged in.");

    if (!["taken", "taken_late", "missed"].includes(status)) {
      throw new Error("Invalid intake status.");
    }

    const medicine = meds.value.find((m) => m.id === med.id);

    if (!medicine || !medicine.times?.includes(med.time)) {
      throw new Error("Scheduled dose not found.");
    }

    const logId = getLogId(user.uid, med.id, date, med.time);

    await setDoc(doc(db, "dose_logs", logId), {
      elderlyId: user.uid,
      medicationId: med.id,
      medicationName: medicine.name,
      dosage: med.dosage || "",
      date,
      scheduledTime: med.time,
      status,
      takenAt: status === "missed" ? null : serverTimestamp(),
      updatedAt: serverTimestamp(),
    });
  }

  // Undo medication intake
  async function undoIntake(med, date) {
    const user = auth.currentUser;

    if (!user) throw new Error("User not logged in.");

    const logId = getLogId(user.uid, med.id, date, med.time);

    await deleteDoc(doc(db, "dose_logs", logId));
  }

  // Clean up Firebase listeners
  onScopeDispose(() => {
    unsubscribeAuth();
    unsubscribe?.();
    unsubscribeIntake?.();
  });

  return {
    meds,
    intake,
    doseLogs,
    loading,
    error,
    intakeLoading,
    intakeError,
    addMedicine,
    updateMedicine,
    removeMedicine,
    recordIntake,
    undoIntake,
  };
}

export function useMedication() {
  return inject("medication");
}