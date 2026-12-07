import { ref, computed, inject, watch } from "vue";
import { onAuthStateChanged } from "firebase/auth";
import { collection, doc, query, where, onSnapshot, addDoc, updateDoc, serverTimestamp } from "firebase/firestore";
import { auth, db } from "../firebase";
const base = (import.meta.env.VITE_API_URL || "http://127.0.0.1:5000").replace(/\/+$/, "");
export function createFamily() {
 const familyMembers = ref([]), selectedPatientId = ref(""), meds = ref([]), doseLogs = ref([]), loading = ref(false), error = ref("");
 const linkMessage = ref(""), linkError = ref("");
 const selectedPatient = computed(() => familyMembers.value.find(p => p.id === selectedPatientId.value) || null);
  let stop = null, stopDoseLogs = null, timer = null, generation = 0;
 async function refreshFamily() {
  const user = auth.currentUser; if (!user) return;
  try {
   const token = await user.getIdToken();
   const response = await fetch(base + "/api/pairing/connected", {headers:{Authorization:`Bearer ${token}`}});
   const result = await response.json();
   if (auth.currentUser?.uid !== user.uid) return;
   if (!response.ok || !result.success) throw Error(result.message || "Unable to load family");
   familyMembers.value = result.data.filter(p => p.role === "elderly" && p.status === "connected");
   if (!selectedPatient.value) selectedPatientId.value = familyMembers.value[0]?.id || "";
  } catch(e) { if(auth.currentUser?.uid === user.uid) {familyMembers.value=[]; selectedPatientId.value=""; error.value=e.message;} }
 }
 onAuthStateChanged(auth, user => {
  clearInterval(timer); familyMembers.value=[]; selectedPatientId.value=""; meds.value=[];
  if (user) {refreshFamily(); timer=setInterval(refreshFamily,5000);}
 });
 watch(selectedPatientId, id => {
  const current = ++generation; stop?.(); stop=null; stopDoseLogs?.(); stopDoseLogs=null; meds.value=[]; doseLogs.value=[]; error.value=""; loading.value=!!id;
  if (!id || !selectedPatient.value) {loading.value=false; return;}
  stop=onSnapshot(query(collection(db,"medications"),where("elderlyId","==",id)), snapshot => {
   if(current!==generation) return;
   meds.value=snapshot.docs.map(d=>({...d.data(),id:d.id})).filter(m=>m.active!==false); loading.value=false;
  }, e=>{if(current===generation){meds.value=[];error.value=e.message;loading.value=false;}});
  stopDoseLogs=onSnapshot(query(collection(db,"dose_logs"),where("elderlyId","==",id)), snapshot => {
   if(current!==generation) return;
   doseLogs.value=snapshot.docs.map(d=>({...d.data(),id:d.id}));
  }, e=>{if(current===generation){doseLogs.value=[];error.value=e.message;}});
 }, {flush:"sync"});
 function selectPatient(id){if(familyMembers.value.some(p=>p.id===id)) selectedPatientId.value=id;}
 function target(id){if(!auth.currentUser || !id || selectedPatient.value?.id!==id) throw Error("Select an approved family member"); return id;}
 async function addMedicine(med,id){const elderlyId=target(id);const {id:ignored,...data}=med;return addDoc(collection(db,"medications"),{...data,elderlyId,active:true,createdAt:serverTimestamp(),updatedAt:serverTimestamp()});}
 async function updateMedicine(med,id){target(id);if(!meds.value.some(m=>m.id===med.id)) throw Error("Medicine unavailable");const {id:mid,elderlyId,createdAt,...data}=med;await updateDoc(doc(db,"medications",mid),{...data,updatedAt:serverTimestamp()});}
 async function removeMedicine(id){target(selectedPatientId.value);if(!meds.value.some(m=>m.id===id)) throw Error("Medicine unavailable");await updateDoc(doc(db,"medications",id),{active:false,remindersEnabled:false,updatedAt:serverTimestamp()});}
 function patientInitial(p){return (p?.name || "?").charAt(0).toUpperCase();}
 async function linkPatient(){linkError.value="Use Profile to send pairing requests.";return false;}
 function disconnect(){linkError.value="Use Profile to manage connections.";}
 return {familyMembers,selectedPatientId,selectedPatient,meds,doseLogs,loading,error,linkMessage,linkError,selectPatient,patientInitial,linkPatient,disconnect,addMedicine,updateMedicine,removeMedicine,refreshFamily};
}
export function useFamily(){return inject("family");}
