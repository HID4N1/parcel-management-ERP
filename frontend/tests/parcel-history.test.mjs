import assert from 'node:assert/strict';
import { test } from 'node:test';
import { historyLines } from '../src/lib/parcel-history.ts';
const money = (value, currency = 'MAD') => `${value} ${currency}`;
const lines = (kind, after, before = {}) => historyLines({ kind, before, after }, money);

test('updates list only the fields that changed', () => {
  const before = { description: 'Livres', total: '220.00', actual_weight: '10.6', delivery_mode: 'PICKUP', delivery_city: '', image_ids: ['a', 'b'] };
  assert.deepEqual(lines('UPDATED', { ...before, description: 'Vêtements', actual_weight: '10.600', delivery_mode: 'HOME_DELIVERY', delivery_city: 'Lyon', image_ids: ['b', 'c', 'd'] }, before), [
    { label: 'Remise', before: 'Retrait en agence', after: 'Livraison à domicile' },
    { label: 'Ville de livraison', before: 'non renseigné', after: 'Lyon' },
    { label: 'Description', before: 'Livres', after: 'Vêtements' },
    { label: 'Photos', after: '2 ajoutées, 1 retirée' },
  ]);
});
test('price events show an earlier amount only when it was adjusted', () => {
  const finalization = { original_amount: '220.00', final_amount: '240.00', adjusted: true };
  assert.deepEqual(lines('PRICE_FINALIZED', { currency: 'MAD', finalization }), [{ label: 'Prix', before: '220.00 MAD', after: '240.00 MAD' }]);
  assert.deepEqual(lines('PRICE_FINALIZED', { currency: 'MAD', finalization: { ...finalization, final_amount: '220.00', adjusted: false } }), [{ label: 'Prix', after: '220.00 MAD' }]);
});
test('payment, label and cancellation events are described; missing data stays silent', () => {
  assert.deepEqual(lines('CASH_COLLECTED', { amount: '220.00', currency: 'MAD', collecting_agency: { name: 'Agence Test' } }), [{ label: 'Montant', after: '220.00 MAD' }, { label: 'Agence', after: 'Agence Test' }]);
  assert.deepEqual(lines('LABEL_ISSUED', { label_id: 'x', payment_state: 'Non payé' }), [{ label: 'Paiement indiqué', after: 'Non payé' }]);
  assert.deepEqual(lines('CANCELLED', { status: 'CANCELLED', financial_follow_up: true }), [{ label: 'Suivi financier', after: 'nécessaire' }]);
  for (const kind of ['REGISTERED', 'UPDATED', 'PRICE_FINALIZED', 'CASH_COLLECTED', 'UNKNOWN']) assert.deepEqual(historyLines({ kind, before: null, after: null }, money), []);
});
