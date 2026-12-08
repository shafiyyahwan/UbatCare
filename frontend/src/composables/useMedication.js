import { ref, reactive, inject, onScopeDispose } from 'vue';
import { onAuthStateChanged } from 'firebase/auth';
import { collection, doc, query, where, onSnapshot, addDoc, updateDoc, serverTimestamp } from 'firebase/firestore';
import { auth, db } from '../firebase';
import { writeIntake } from '../utils/medicineStock';

export function createMedication() {
  const meds = ref([]);
  const intake = reactive({});
  const doseLogs = ref([]);
  const loading = ref(true);
  const error = ref('');
  const intakeLoading = ref(true);
  const intakeError = ref('');
  let unsubscribe = null;
  let unsubscribeIntake = null;
  const unsubscribeAuth = onAuthStateChanged(auth, user => {
    unsubscribe?.(); unsubscribeIntake?.();
    meds.value = []; doseLogs.value = [];
    Object.keys(intake).forEach(key => delete intake[key]);
    error.value = ''; intakeError.value = '';
    loading.value = !!user; intakeLoading.value = !!user;
    if (!user) return;
    const q = query(collection(db,'medications'),where('elderlyId','==',user.uid));
    unsubscribe = onSnapshot(q,snapshot => {
      if (auth.currentUser?.uid !== user.uid) return;
      meds.value = snapshot.docs.map(item => ({...item.data(),id:item.id})).filter(med => med.active !== false);
      loading.value = false; error.value = '';
    },err => { if(auth.currentUser?.uid !== user.uid) return; error.value=err.message; loading.value=false; });
    const intakeQuery = query(collection(db,'dose_logs'),where('elderlyId','==',user.uid));
    unsubscribeIntake = onSnapshot(intakeQuery,snapshot => {
      if (auth.currentUser?.uid !== user.uid) return;
      doseLogs.value = snapshot.docs.map(item => ({...item.data(),id:item.id}));
      Object.keys(intake).forEach(key => delete intake[key]);
      doseLogs.value.forEach(log => {
        intake[`${log.medicationId}|${log.date}|${log.scheduledTime}`] = {...log,taken:['taken','taken_late'].includes(log.status)};
      });
      intakeLoading.value=false; intakeError.value='';
    },err => { if(auth.currentUser?.uid !== user.uid) return; intakeError.value=err.message; intakeLoading.value=false; });
  });
  async function addMedicine(med) {
    const user = auth.currentUser;
    if (!user) throw new Error('User not logged in.');
    const {id,...data}=med;
    return await addDoc(collection(db,'medications'),{...data,elderlyId:user.uid,active:true,createdAt:serverTimestamp(),updatedAt:serverTimestamp()});
  }
  async function updateMedicine(updated) {
    const {id,elderlyId,createdAt,...data}=updated;
    await updateDoc(doc(db,'medications',String(id)),{...data,updatedAt:serverTimestamp()});
  }
  async function removeMedicine(id) {
    await updateDoc(doc(db,'medications',String(id)),{active:false,remindersEnabled:false,updatedAt:serverTimestamp()});
  }
  async function recordIntake(med,date,status) {
    if (!['taken','taken_late','missed'].includes(status)) throw new Error('Invalid intake status.');
    await writeIntake(med,date,status);
  }
  async function undoIntake(med,date) { await writeIntake(med,date,null); }
  onScopeDispose(() => { unsubscribeAuth(); unsubscribe?.(); unsubscribeIntake?.(); });
  return {meds,intake,doseLogs,loading,error,intakeLoading,intakeError,addMedicine,updateMedicine,removeMedicine,recordIntake,undoIntake};
}
export function useMedication() { return inject('medication'); }
