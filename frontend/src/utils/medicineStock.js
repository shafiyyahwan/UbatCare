// Inventory is an estimate of the user's confirmed supply, not a dosing instruction.
import { collection, doc, runTransaction, serverTimestamp } from 'firebase/firestore';
import { auth, db } from '../firebase';

export const stockRef = (id) => doc(db, 'medication_stock', String(id));
const round = (n) => Math.round(n * 1e6) / 1e6;
export function numeric(value) {
  if (typeof value !== 'number' && typeof value !== 'string') return null;
  if (String(value).trim() === '') return null;
  const n = Number(value);
  return Number.isFinite(n) && n >= 0 && n <= 1e9 ? n : null;
}
export function doseUnit(med) {
  const u = String(med?.manual?.unit || '').trim();
  return u && u.toLowerCase() !== 'other' ? u : '';
}
export function doseAmount(med) {
  const m = med?.manual;
  if (m?.noFixedQuantity || m?.noFixedDose || m?.noFixedAmount) return null;
  const amount = numeric(m?.amount);
  return amount > 0 && doseUnit(med) ? amount : null;
}
export function malaysiaDate(date = new Date()) {
  const parts = new Intl.DateTimeFormat('en-CA', {timeZone:'Asia/Kuala_Lumpur',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(date);
  const p = Object.fromEntries(parts.map(x => [x.type,x.value]));
  return `${p.year}-${p.month}-${p.day}`;
}
export function expiryStatus(value, today = malaysiaDate()) {
  const s = String(value || '').trim();
  if (!s) return null;
  if (/^\d{4}-(0[1-9]|1[0-2])$/.test(s)) {
    if (s < today.slice(0,7)) return {label:'Expired', level:'danger'};
    if (s === today.slice(0,7)) return {label:'Expiry month — verify label',level:'warning'};
    return {label:`Expiry: ${s}`,level:'neutral'};
  }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return {label:'Check expiry date on label',level:'warning'};
  const date = new Date(`${s}T00:00:00Z`);
  if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0,10) !== s) return {label:'Check expiry date on label',level:'warning'};
  const days = (date.getTime() - Date.parse(`${today}T00:00:00Z`))/86400000;
  if (days < 0) return {label:'Expired',level:'danger'};
  if (days === 0) return {label:'Expires today',level:'warning'};
  if (days <= 30) return {label:`Expires in ${days} day${days===1?'':'s'}`,level:'warning'};
  return {label:`Expiry: ${s}`,level:'neutral'};
}
export function isExpired(med, today = malaysiaDate()) {
  return expiryStatus(med?.more?.expiry_date, today)?.label === 'Expired';
}
export function stockStatus(stock, med) {
  if (!stock) return null;
  if (stock.unit !== doseUnit(med) || !doseAmount(med)) return {label:'Verify stock unit / quantity',level:'warning'};
  if (stock.remaining < 0) return {label:'Stock discrepancy — check supply',level:'danger'};
  if (stock.remaining === 0) return {label:'Out of stock (recorded)',level:'danger'};
  if (stock.remaining <= 5) return {label:'Low stock (recorded)',level:'warning'};
  return {label:'Stock recorded',level:'neutral'};
}
// A new count starts a new revision. Old intake corrections cannot modify it.
export async function setStockCount(med, value) {
  const uid = auth.currentUser?.uid;
  const amount = numeric(value);
  if (!uid || amount === null || !doseAmount(med)) throw new Error('Confirm a valid stock count and matching unit.');
  const mref = doc(db,'medications',String(med.id));
  const sref = stockRef(med.id);
  const revision = doc(collection(db,'medication_stock')).id;
  await runTransaction(db, async tx => {
    const current = await tx.get(mref);
    const old = await tx.get(sref);
    if (auth.currentUser?.uid !== uid || !current.exists()) throw new Error('Medicine is unavailable.');
    const data = current.data();
    if (data.active === false || data.elderlyId !== med.elderlyId || doseUnit(data) !== doseUnit(med) || !doseAmount(data)) throw new Error('Medicine changed. Reopen it before updating stock.');
    if (old.exists() && old.data().elderlyId !== data.elderlyId) throw new Error('Stock owner mismatch.');
    tx.set(sref,{elderlyId:data.elderlyId,remaining:round(amount),unit:doseUnit(data),revision,countedAt:serverTimestamp(),updatedAt:serverTimestamp()});
  });
}
const taken = status => ['taken','taken_late'].includes(status);
// Pure accounting calculation. Never infer a dose from strength, OCR text, or an unknown unit.
export function applyStockChange(stock, previous, nextStatus, medicine, scheduledMs) {
  const effect = previous?.stockEffect;
  const sameRevision = stock && effect?.revision === stock.revision && Number.isFinite(effect.amount) && effect.amount > 0;
  const wasTaken = taken(previous?.status);
  const isTaken = taken(nextStatus);
  if (!stock || !Number.isFinite(stock.remaining)) return {delta:0,effect:null};
  if (wasTaken && isTaken) return {delta:0,effect:sameRevision ? effect : null};
  if (wasTaken && !isTaken) return {delta:sameRevision ? effect.amount : 0,effect:null};
  if (!isTaken) return {delta:0,effect:null};
  const amount = doseAmount(medicine);
  const countedMs = stock.countedAt?.toMillis?.();
  // Earlier scheduled records might already be included in the user's physical count.
  if (!amount || stock.unit !== doseUnit(medicine) || !Number.isFinite(countedMs) || scheduledMs < countedMs) return {delta:0,effect:null};
  return {delta:-amount,effect:{revision:stock.revision,amount}};
}
// Keep intake and stock in the same transaction so retries do not deduct twice.
export async function writeIntake(med, date, status) {
  const uid = auth.currentUser?.uid;
  if (!uid) throw new Error('User not logged in.');
  if (status !== null && !['taken','taken_late','missed'].includes(status)) throw new Error('Invalid intake status.');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || !/^([01]\d|2[0-3]):[0-5]\d$/.test(med.time)) throw new Error('Invalid scheduled dose.');
  const scheduledMs = Date.parse(`${date}T${med.time}:00+08:00`);
  if (!Number.isFinite(scheduledMs)) throw new Error('Invalid date.');
  const mref = doc(db,'medications',String(med.id));
  const lref = doc(db,'dose_logs',`${uid}_${med.id}_${date}_${med.time.replace(':','')}`);
  const sref = stockRef(med.id);
  await runTransaction(db, async tx => {
    const ms = await tx.get(mref);
    const ls = await tx.get(lref);
    const ss = await tx.get(sref);
    if (auth.currentUser?.uid !== uid || !ms.exists() || ms.data().elderlyId !== uid) throw new Error('Medicine is unavailable.');
    const medicine = ms.data();
    const previous = ls.exists() ? ls.data() : null;
    if (previous && previous.elderlyId !== uid) throw new Error('Intake owner mismatch.');
    if (status !== null && (medicine.active === false || !medicine.times?.includes(med.time))) throw new Error('Scheduled dose not found.');
    const stock = ss.exists() ? ss.data() : null;
    if (stock && stock.elderlyId !== uid) throw new Error('Stock owner mismatch.');
    const result = applyStockChange(stock,previous,status,medicine,scheduledMs);
    if (result.delta) tx.update(sref,{remaining:round(stock.remaining + result.delta),updatedAt:serverTimestamp()});
    if (status === null) { if (ls.exists()) tx.delete(lref); return; }
    tx.set(lref,{elderlyId:uid,medicationId:med.id,medicationName:medicine.name,dosage:med.dosage || '',date,scheduledTime:med.time,status,takenAt:status==='missed'?null:(taken(previous?.status)&&previous.takenAt?previous.takenAt:serverTimestamp()),updatedAt:serverTimestamp(),stockEffect:result.effect});
  });
}
