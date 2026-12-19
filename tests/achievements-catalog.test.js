'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {badges, legacyArchive} = require('../achievements-catalog.js');
const thresholds = {
  dayStreak:[3,7,14,30], attendanceWeeks:[4,8,12,26],
  orders:[1,10,50,100,500,1000,2000,3000,5000,10000], shiftOrders:[30,35,40,45,50],
  shiftIncome:[100,200,250,300,500], totalIncome:[1000,5000,10000,15000,25000,50000,100000],
  weekIncome:[800,1000,1200], streak800:[3,5,10,12], streak1000:[2,4],
  weeks800:[5,10,25,50], weeks1000:[5,10,25], weeks1200:[2,5,10],
  totalTip:[100,500,1000,2000,5000], customerTip:[15,30],
  km:[100,500,1000,3000,5000,10000], hour:[22,25,28,30],
  night:[10,25,50,100], morning:[5,20,50], weekend:[50,200,500,1000],
  platformPair:[10,50,100], mixedShift:[1,10,25,50,100], rain:[5], cold:[5], snow:[5]
};
const units = {
  dayStreak:'日', attendanceWeeks:'週', orders:'單', shiftOrders:'單', shiftIncome:'cents',
  totalIncome:'cents', weekIncome:'cents', streak800:'週', streak1000:'週', weeks800:'週',
  weeks1000:'週', weeks1200:'週', totalTip:'cents', customerTip:'cents', km:'km100',
  hour:'hourCents', night:'班', morning:'班', weekend:'單', platformPair:'單',
  mixedShift:'班', rain:'班', cold:'班', snow:'班'
};
test('each fixed programme target appears exactly once, in integer engine units', () => {
  assert.deepEqual([...new Set(badges.map(b=>b.metric))].sort(), Object.keys(thresholds).sort());
  for(const [metric, values] of Object.entries(thresholds)) {
    const defs = badges.filter(b=>b.metric===metric);
    const scale = ['cents','hourCents','km100'].includes(units[metric]) ? 100 : 1;
    assert.deepEqual(defs.map(b=>b.target), values.map(v=>v*scale), metric);
    assert.ok(defs.every(b=>b.unit===units[metric] && Number.isSafeInteger(b.target)));
  }
  assert.deepEqual(badges.filter(b=>b.strict).map(b=>b.id), ['tipBig','tipGod']);
  assert.deepEqual(badges.filter(b=>b.metric==='weekIncome').map(b=>b.tier), ['白銀','黃金','鑽石']);
});
test('every badge has a unique stable ID and legible Traditional Chinese copy', () => {
  for(const key of ['id','name']) assert.equal(new Set(badges.map(b=>b[key])).size, badges.length, key);
  for(const b of badges) {
    for(const key of ['category','name','description']) assert.match(b[key], /[\u3400-\u9fff]/);
    assert.match(b.id,/^[A-Za-z][A-Za-z0-9]*$/);assert.ok(b.icon);assert.ok(['青銅','白銀','黃金','鑽石'].includes(b.tier));
  }
  assert.equal(new Set(badges.map(b=>b.category)).size,12);
  assert.ok(Object.isFrozen(badges) && badges.every(b=>Object.isFrozen(b)));
});
test('pre-upgrade IDs still resolve, retired hourly awards stay out of verified denominator', () => {
  const prior = ('streak3 streak7 streak14 streak30 ord1 ord10 ord50 ord100 ord500 ord1000 ' +
    'day100 day200 day300 day500 tot1k tot5k tot10k tot25k tip100 tip500 tip1k tipBig tipGod '+
    'night10 night50 morn5 wknd50 allPlat master km100 km500 km1000 km5000 hr25 hr35 hr50 rain cold').split(' ');
  const ids = [...badges,...legacyArchive].map(b=>b.id);
  for(const id of prior) assert.equal(ids.filter(k=>k===id).length,1,id);
  assert.deepEqual(legacyArchive.map(b=>b.id),['hr35','hr50']);
  assert.ok(!badges.some(b=>b.id==='hr35' || b.id==='hr50'));
});
test('browser and Node receive the same standalone catalogue', () => {
  const ctx={};vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../achievements-catalog.js'),'utf8'),ctx);
  assert.equal(JSON.stringify(ctx.DKCatalog),JSON.stringify({badges,legacyArchive}));
});
