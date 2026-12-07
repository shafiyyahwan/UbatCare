"""UbatCare fictional demo data. Never use for real medication management.
Dry run by default; --apply creates missing demo documents only.
Run locally with your existing Firebase Admin credentials.
"""
import argparse
from datetime import datetime, timedelta, timezone, time

MYT = timezone(timedelta(hours=8))
DEMO_TAG = 'ubatcare_demo_v1'
MEDICINES = [
    ('a', 'Demo Medicine A', ['00:30', '08:00'], 'Tablet(s)'),
    ('b', 'Demo Medicine B', ['03:00', '18:00'], 'Capsule(s)'),
    ('c', 'Demo Medicine C', ['08:00'], 'Tablet(s)'),
    ('d', 'Demo Medicine D', ['12:00'], 'Tablet(s)'),
    ('e', 'Demo Medicine E', ['20:00'], 'Capsule(s)'),
]


def build_plan(uid, now):
    today = now.date()
    start = today - timedelta(days=29)
    medicines = {}
    logs = {}
    for index, (suffix, name, times, unit) in enumerate(MEDICINES):
        med_id = f'demo_{uid}_{suffix}'
        created = datetime.combine(start, time(0), MYT) + timedelta(minutes=index)
        schedule = [{'time': t, 'dayOffset': 0} for t in times]
        qty = f'1 {unit}'
        notes = 'Fictional demo data only. Not a prescription or medication instruction.'
        medicines[med_id] = {
            'elderlyId': uid, 'name': name, 'purpose': 'Demo only',
            'dosage': qty, 'quantity': qty, 'strength': '',
            'instructions': 'Not stated', 'meal_instruction': 'Not stated',
            'additional_instructions': notes, 'frequency': f'{len(times)} times / day',
            'times': times, 'scheduleTimes': times, 'schedule': schedule,
            'more': {'quantity_supplied': '', 'medicine_source': 'Demo only',
                     'expiry_date': '', 'additional_notes': notes},
            'manual': {'name': name, 'purpose': 'Demo only', 'strength': '',
                       'amount': '1', 'unit': unit, 'frequency': len(times),
                       'times': times, 'schedule': schedule, 'meal': 'Not stated',
                       'quantity': '', 'manufacturer': '', 'source': 'Demo only',
                       'expiry': '', 'notes': notes, 'timezone': 'Asia/Kuala_Lumpur',
                       'status': 'confirmed', 'remindersEnabled': True},
            'source': 'manual', 'status': 'confirmed', 'active': True,
            'remindersEnabled': True, 'createdAt': created, 'updatedAt': created,
            'demoSeed': DEMO_TAG,
        }
    # All historic dates; today only records elapsed doses, leaving the most
    # recent due time pending (if there is more than one due time).
    due_today = sorted({t for _, _, ts, _ in MEDICINES for t in ts
                        if datetime.combine(today, time.fromisoformat(t), MYT) <= now})
    pending_today = due_today[-1] if len(due_today) > 1 else None
    for offset in range(30):
        day = start + timedelta(days=offset)
        date = day.isoformat()
        for i, (suffix, name, times, unit) in enumerate(MEDICINES):
            med_id = f'demo_{uid}_{suffix}'
            for j, slot in enumerate(times):
                scheduled = datetime.combine(day, time.fromisoformat(slot), MYT)
                if scheduled > now:
                    continue
                if day == today:
                    if slot == pending_today:
                        continue
                    status = 'taken'
                else:
                    n = (offset * 17 + i * 7 + j * 3) % 20
                    status = 'missed' if n in (0, 1, 2) else 'taken_late' if n in (3, 4, 5) else 'taken'
                recorded = min(now, scheduled + timedelta(minutes=45 if status == 'taken_late' else 5))
                log_id = f"{uid}_{med_id}_{date}_{slot.replace(':', '')}"
                logs[log_id] = {
                    'elderlyId': uid, 'medicationId': med_id,
                    'medicationName': name, 'dosage': f'1 {unit}',
                    'date': date, 'scheduledTime': slot, 'status': status,
                    'takenAt': None if status == 'missed' else recorded,
                    'updatedAt': recorded, 'demoSeed': DEMO_TAG,
                }
    return medicines, logs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--uid', required=True, help='UID of the dedicated elderly demo account')
    parser.add_argument('--project', default='ubatcare-7b3d9', help='Expected Firebase project ID')
    parser.add_argument('--apply', action='store_true', help='Actually create demo documents')
    args = parser.parse_args()
    uid = args.uid.strip()
    if not uid or '/' in uid:
        parser.error('Invalid UID.')

    import firebase_admin
    from firebase_admin import credentials, firestore
    cred = credentials.ApplicationDefault()
    if cred.project_id != args.project:
        raise SystemExit(f'Wrong or unknown credential project: {cred.project_id!r}. Expected {args.project!r}. No writes made.')
    app = firebase_admin.initialize_app(cred, {'projectId': args.project})
    db = firestore.client(app)
    user = db.collection('users').document(uid).get()
    profile = user.to_dict() or {}
    if not user.exists or profile.get('role') != 'elderly':
        raise SystemExit('Target user does not exist or is not elderly. No writes made.')
    if profile.get('linkedPatients'):
        raise SystemExit('Target already has linked family members. Use a separate unpaired demo account. No writes made.')

    now = datetime.now(MYT)
    medicines, logs = build_plan(uid, now)
    planned = [(db.collection('medications').document(k), v) for k, v in medicines.items()]
    planned += [(db.collection('dose_logs').document(k), v) for k, v in logs.items()]
    existing = {s.reference.path: s for s in db.get_all([r for r, _ in planned]) if s.exists}
    for ref, payload in planned:
        snapshot = existing.get(ref.path)
        if snapshot is None:
            continue
        data = snapshot.to_dict() or {}
        if data.get('demoSeed') != DEMO_TAG or data.get('elderlyId') != uid:
            raise SystemExit(f'Unexpected document collision: {ref.path}. No writes made.')
        if ref.parent.id == 'medications' and (data.get('active') is False or data.get('times') != payload['times'] or data.get('name') != payload['name']):
            raise SystemExit('A seeded medicine was modified or removed. Use a fresh demo account rather than reseeding. No writes made.')
    missing = [(r, d) for r, d in planned if r.path not in existing]
    print(f'Project: {args.project}; Malaysia date: {now.date()}')
    print(f'Planned: {len(medicines)} fictional medicines and {len(logs)} intake logs.')
    print(f'Existing demo documents: {len(existing)}; new documents: {len(missing)}.')
    print('No users, caregivers, pairing, settings or existing documents will be modified.')
    if not args.apply:
        print('DRY RUN: no writes made. Add --apply only for your dedicated demo account.')
        return
    if not missing:
        print('Nothing to create.')
        return
    # Fewer than 500 writes for this plan: create-only batch prevents overwrites.
    batch = db.batch()
    for ref, data in missing:
        batch.create(ref, data)
    batch.commit()
    print(f'SUCCESS: created {len(missing)} demo documents.')


if __name__ == '__main__':
    main()
