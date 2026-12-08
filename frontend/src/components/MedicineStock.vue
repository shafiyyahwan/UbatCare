<script setup>
import { computed, ref, watch, onUnmounted } from 'vue';
import { onSnapshot } from 'firebase/firestore';
import { stockRef, setStockCount, stockStatus, expiryStatus, doseUnit, doseAmount, numeric, malaysiaDate } from '../utils/medicineStock';

const props = defineProps({
  med: { type: Object, required: true },
  compact: { type: Boolean, default: false },
});
const stock = ref(null);
const loading = ref(true);
const error = ref('');
const editing = ref(false);
const count = ref('');
const saving = ref(false);
const today = ref(malaysiaDate());
const timer = setInterval(() => { today.value = malaysiaDate(); },60000);
const unit = computed(() => doseUnit(props.med));
const trackable = computed(() => !!doseAmount(props.med));
const supply = computed(() => numeric(props.med.more?.quantity_supplied));
const expiry = computed(() => expiryStatus(props.med.more?.expiry_date,today.value));
const status = computed(() => stockStatus(stock.value,props.med));
const warnings = computed(() => [expiry.value, status.value].filter(s => s && s.level !== 'neutral'));
const warningLevel = computed(() => warnings.value.some(s => s.level === 'danger') ? 'danger' : 'warning');
const warningText = computed(() => warnings.value.map(s => s.label).join(' · '));
let stop;
let version = 0;
watch(() => [props.med.id,props.med.elderlyId], ([id]) => {
  const v = ++version;
  stop?.(); stock.value=null; loading.value=true; error.value=''; editing.value=false;
  if (!id) { loading.value=false; return; }
  stop=onSnapshot(stockRef(id),snap=>{
    if(v!==version)return;
    stock.value=snap.exists()?snap.data():null; loading.value=false;
  },()=>{ if(v!==version)return; loading.value=false; error.value='Stock could not be loaded.'; });
},{immediate:true});
onUnmounted(()=>{ ++version; stop?.(); clearInterval(timer); });
function openCount() {
  if (loading.value || !trackable.value) return;
  count.value = stock.value?.unit === unit.value && stock.value.remaining >= 0 ? String(stock.value.remaining) : '';
  editing.value=true; error.value='';
}
async function saveCount() {
  if (saving.value || numeric(count.value)===null || !trackable.value) return;
  const target = props.med;
  const v=version;
  saving.value=true; error.value='';
  try { await setStockCount(target,count.value); if(v===version) editing.value=false; }
  catch(e){ if(v===version) error.value=e.message || 'Unable to save stock.'; }
  finally { saving.value=false; }
}
</script>
<template>
  <span v-if="compact" class="compact-stock-warning" :class="warningLevel" v-show="warnings.length" role="img" :aria-label="warningText" :title="warningText">
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M10.3 3.9 2.5 18a2 2 0 0 0 1.7 3h15.6a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" />
      <path d="M12 9v4m0 4h.01" />
    </svg>
  </span>
  <div v-else class="stock-panel">
    <div v-if="expiry" class="stock-line" :class="expiry.level">
      <span class="stock-label">
        <svg v-if="expiry.level !== 'neutral'" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M10.3 3.9 2.5 18a2 2 0 0 0 1.7 3h15.6a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" />
          <path d="M12 9v4m0 4h.01" />
        </svg>
        {{ expiry.label }}
      </span>
    </div>
    <p v-if="expiry?.label === 'Expired'" class="stock-note">Excluded from the daily schedule and reminders because the recorded supply is expired. Check with a pharmacist about replacement supply and your prescribed treatment. Update the expiry date when you confirm a replacement.</p>
    <p v-else-if="expiry?.level === 'warning'" class="stock-note">Check the medicine label and consult a pharmacist about expired or uncertain stock.</p>
    <p v-if="loading" class="stock-note">Loading stock…</p>
    <template v-else>
      <div v-if="stock" class="stock-line" :class="status?.level">
        <span class="stock-label">
          <svg v-if="status && status.level !== 'neutral'" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M10.3 3.9 2.5 18a2 2 0 0 0 1.7 3h15.6a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" />
            <path d="M12 9v4m0 4h.01" />
          </svg>
          {{ status?.label }}
        </span>
        <strong>{{ Math.max(0, stock.remaining) }} {{ stock.unit }}</strong>
      </div>
      <p v-else class="stock-note">{{ supply === null ? 'Stock not recorded.' : `Original supply: ${supply} (unit to be confirmed).` }}</p>
      <p v-if="stock" class="stock-note">Estimated from recorded intake since your last confirmed count. Check actual supply regularly.</p>
      <button v-if="trackable && !editing && !error" type="button" class="stock-action" @click="openCount">{{ stock ? 'Update stock / refill' : 'Set current stock (optional)' }}</button>
      <p v-if="!trackable" class="stock-note">Automatic tracking needs a confirmed fixed quantity and matching unit.</p>
      <form v-if="editing" class="stock-edit" @submit.prevent="saveCount">
        <label>Actual quantity remaining ({{ unit }})
          <input v-model="count" type="number" min="0" max="1000000000" step="any" inputmode="decimal" required :disabled="saving" placeholder="Enter confirmed count" />
        </label>
        <p class="stock-note">Confirm the actual remaining amount, including any refill. Earlier scheduled doses will not be deducted from this new count.</p>
        <div class="stock-buttons">
          <button type="button" :disabled="saving" @click="editing=false">Cancel</button>
          <button class="stock-action" type="submit" :disabled="saving || numeric(count)===null">{{ saving ? 'Saving…' : 'Save stock' }}</button>
        </div>
      </form>
    </template>
    <p v-if="error" role="alert" class="stock-note danger">{{ error }}</p>
  </div>
</template>
<style scoped>
.compact-stock-warning { display:inline-flex; align-items:center; vertical-align:middle; flex-shrink:0; margin-left:5px; }
.compact-stock-warning.warning { color:#a16207; }
.compact-stock-warning.danger { color:#b91c1c; }

.stock-panel { padding:12px 14px; border:1px solid var(--border); border-radius:14px; background:white; display:grid; gap:8px; font-size:12px; min-width:0; }
.stock-line { display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap; font-weight:600; color:var(--primary-dark); overflow-wrap:anywhere; }
.stock-label { display:flex; align-items:center; gap:7px; min-width:0; }
.stock-label svg { flex-shrink:0; }
.stock-line.warning { color:#92400e; background:#fff4db; border:1px solid #f3d394; border-radius:10px; padding:9px 10px; }
.stock-line.danger { color:#b91c1c; background:#fdeaea; border:1px solid #f3cccc; border-radius:10px; padding:9px 10px; }
.danger { color:#b91c1c; }
.stock-note { margin:0; color:var(--muted); font-size:11px; line-height:1.5; }
.stock-action,.stock-buttons button { border:1px solid var(--border); border-radius:10px; min-height:40px; padding:8px 12px; font:inherit; font-weight:600; color:var(--primary-dark); background:var(--lavender); cursor:pointer; }
.stock-buttons { display:flex; gap:8px; }
.stock-buttons button { flex:1; }
.stock-buttons button.stock-action { background:var(--primary-dark); color:white; }
.stock-edit { display:grid; gap:8px; }
.stock-edit label { display:grid; gap:6px; font-weight:600; }
.stock-edit input { width:100%; min-width:0; border:1px solid var(--border); border-radius:10px; padding:10px; font:inherit; }
button:disabled { opacity:.5; cursor:default; }
</style>
