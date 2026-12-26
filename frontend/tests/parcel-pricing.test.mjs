import assert from 'node:assert/strict';
import { test } from 'node:test';
import { pricingInputKey, agreedAmount, validDecision, decisionPayload } from '../src/lib/parcel-pricing.ts';

const quote = { quote: { pricing_type: 'STANDARD', delivery_mode: 'PICKUP', final_amount: '220.00', currency: 'MAD', settings: { minimum_standard_price: '200.00', minimum_forfait_price: '250.00' } }, quote_token: 'server-token' };
test('automatic quote keys accept valid inputs and exclude irrelevant values', () => {
  assert.deepEqual(JSON.parse(pricingInputKey({ pricing_type:'STANDARD', delivery_mode:'PICKUP', actual_weight:'10.600', manual_amount:'999' })), { pricing_type:'STANDARD', delivery_mode:'PICKUP', actual_weight:'10.600' });
  for(const actual_weight of ['', '0', '-1', 'NaN', '10.', '1.1234']) assert.equal(pricingInputKey({ pricing_type:'STANDARD', delivery_mode:'PICKUP', actual_weight }), '');
  assert.notEqual(pricingInputKey({ pricing_type:'STANDARD', delivery_mode:'PICKUP', actual_weight:'10' }),pricingInputKey({ pricing_type:'STANDARD', delivery_mode:'HOME_DELIVERY', actual_weight:'10' }));
  assert.deepEqual(JSON.parse(pricingInputKey({ pricing_type:'FORFAIT', delivery_mode:'PICKUP', actual_weight:'10', manual_amount:'300.00' })), { pricing_type:'FORFAIT', delivery_mode:'PICKUP', manual_amount:'300.00' });
});
test('finalization always requires an explicit choice', () => {
  assert.equal(validDecision(quote,{action:'',amount:'',reason:''}),false);
  assert.equal(validDecision(null,{action:'CONFIRM',amount:'',reason:''}),false);
  assert.equal(validDecision(quote,{action:'CONFIRM',amount:'',reason:''}),true);
});
test('modification requires a reason and the configured minimum for each type', () => {
  assert.equal(validDecision(quote,{action:'MODIFY',amount:'199.99',reason:'Remise'}),false);
  assert.equal(validDecision(quote,{action:'MODIFY',amount:'210',reason:''}),false);
  assert.equal(validDecision(quote,{action:'MODIFY',amount:'200.00',reason:'Accord'}),true);
  const forfait={...quote,quote:{...quote.quote,pricing_type:'FORFAIT'}};
  assert.equal(validDecision(forfait,{action:'MODIFY',amount:'249.99',reason:'Accord'}),false);
  assert.equal(validDecision(forfait,{action:'MODIFY',amount:'250.00',reason:'Accord'}),true);
});
test('confirmation cannot accidentally submit a previously entered adjusted amount', () => {
  const choice={action:'CONFIRM',amount:'1.00',reason:'Ancienne saisie'};
  assert.equal(agreedAmount(quote,choice),'220.00');
  assert.deepEqual(decisionPayload(choice),{price_action:'CONFIRM'});
  assert.deepEqual(decisionPayload({action:'MODIFY',amount:'250.00',reason:'Accord'}),{price_action:'MODIFY',final_amount:'250.00',adjustment_reason:'Accord'});
});

test('single editable price defaults to the calculated price and infers adjustments', async () => {
  const { effectiveDecision, decisionFromAmount } = await import('../src/lib/parcel-pricing.ts');
  assert.deepEqual(effectiveDecision(quote, { action:'', amount:'', reason:'' }), { action:'CONFIRM', amount:'220.00', reason:'' });
  assert.equal(decisionFromAmount(quote, '220', '').action, 'CONFIRM');
  assert.equal(decisionFromAmount(quote, '250.00', 'Accord').action, 'MODIFY');
  assert.equal(validDecision(quote, decisionFromAmount(quote, '250.00', '')), false);
  assert.equal(validDecision(quote, decisionFromAmount(quote, '250.00', 'Accord')), true);
});
