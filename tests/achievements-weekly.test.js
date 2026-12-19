'use strict';
// Synthetic, normalized facts. These tests exercise the historical replay independently of the importer.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { replay } = require('../achievements-engine.js');

const key = (week, day = 0) => {
  const d = new Date('2024-04-01T12:00:00Z');
  d.setUTCDate(d.getUTCDate() + 7 * week + day);
  return d.toISOString().slice(0, 10);
};
const event = (day,cents,orders=1,recordId=day,over={}) =>
  ({day,incomeCents:cents,orders,tipCents:0,tipKnown:true,platform:'ue',recordId,...over});
const shift = (day,incomeCents,orders,eligibleMinutes,id=day,over={}) => ({
  day, id, incomeCents,orders,eligibleMinutes,startMinute:600,km100:0,platformOrders:{ue:orders},
  completeIncome:true,shiftLinked:true,customerTips:[],tripTips:[],weather:[],...over
});
const go = (events,today,shifts=[],legacy={}) => replay({events,shifts,quality:{}},legacy,today);
const badge = (model,id) => { const b=model.badges.find(x=>x.id===id);assert.ok(b,id);return b; };
const pb = (model,id) => model.pbs.find(x=>x.key===id);
const week = (w,cents=80000) => [
  event(key(w,0),20000,1),event(key(w,2),30000,1),event(key(w,4),cents-50000,1)
];

test('weekly tiers cross on individual work days, not the week-end or import day', () => {
  const events=[
    event(key(0,0),80500,1),event(key(0,1),-600,0),
    event(key(1,0),40000,1),event(key(1,1),40000,1),
    event(key(1,2),20000,1),event(key(1,3),20250,1)
  ];
  const m=go(events,key(1,4));
  assert.deepEqual(m.week.rows.map(x=>x.count),[1,1,1]);
  assert.deepEqual(m.week.rows.map(x=>x.firstDay),[key(1,1),key(1,2),key(1,3)]);
  assert.deepEqual(['week800','week1000','week1200'].map(id=>badge(m,id).earnedDate),[key(1,1),key(1,2),key(1,3)]);
  assert.equal(m.week.tier,3); assert.equal(m.week.cents,120250);assert.equal(m.week.overCents,250);
  assert.equal(m.week.nextCents,null);assert.equal(m.week.isRecord,true);
  assert.deepEqual(m.weeks.find(w=>w.start===key(0)).firstHits,[null,null,null], 'a final correction removed this tier');
});

test('calendar week thresholds are independent; exact equality counts and cannot double-count a week', () => {
  const e=[...week(0,79999),...week(1,80000),...week(2,100000),...week(3,120000)];
  const m=go(e,key(3,6));assert.deepEqual(m.week.rows.map(w=>w.count),[3,2,1]);
  assert.deepEqual(m.weeks.map(w=>w.tier),[3,2,1,0]);
  assert.equal(m.week.rows[0].longest,3); assert.deepEqual(m.week.rows[0].range,[key(1),key(3,6)]);
  assert.equal(badge(m,'chain800x3').earnedDate,key(3,4));
  assert.equal(badge(m,'chain1000x2').earnedDate,key(3,4));
  const corrected=e.map(r=>r.day===key(2,4)?{...r,incomeCents:r.incomeCents-25000}:r);
  const rebuilt=go(corrected,key(3,6),[],{chain800x3:123});
  assert.deepEqual(rebuilt.week.rows.map(w=>w.count),[2,1,1]);
  assert.equal(badge(rebuilt,'chain800x3').earnedDate,null);
  assert.equal(badge(rebuilt,'chain1000x2').earnedDate,null);
  assert.equal(rebuilt.ledger.earned.chain800x3,undefined);
});

test('completed missing and sub-threshold weeks interrupt; an open incomplete week is not a failure', () => {
  const base=[...week(0),...week(1),...week(2),...week(3)];
  const currentPartial=[...base,event(key(4,0),20000)];
  const m=go(currentPartial,key(4,1));
  assert.equal(m.week.rows[0].streak,4); assert.equal(m.attendance.current,4);
  assert.equal(badge(m,'attWeeks4').earnedDate,key(3,4));
  assert.equal(badge(m,'chain800x3').earnedDate,key(2,4));
  assert.equal(m.week.cents,20000);assert.equal(m.week.stillOpen,true);
  for(const e of [base,currentPartial]){
    const after=go(e,key(5));assert.equal(after.week.rows[0].streak,0);assert.equal(after.attendance.current,0);
    assert.equal(after.week.rows[0].longest,4);assert.equal(after.attendance.longest,4);
    assert.equal(badge(after,'chain800x5').value,0,'an unearned streak restarts at zero, not its historical record');
    assert.equal(badge(after,'attWeeks8').value,0);
  }
  const later=go([...currentPartial,...week(5)],key(5,5));
  assert.equal(later.week.rows[0].streak,1);assert.equal(later.week.rows[0].longest,4);
  assert.equal(badge(later,'count800x5').earnedDate,key(5,4));
  assert.equal(badge(later,'count800x5').evidence.at(-1).day,key(5,4));
});

test('three separate work days must have completed deliveries; reimbursement alone is not attendance', () => {
  const first=Array.from({length:3},(_,i)=>event(key(0),100,1,'same-'+i));
  const two=[...first,event(key(0,1),50,1),event(key(0,2),900,0)];
  const m=go(two,key(0,2));
  assert.equal(m.attendance.current,0);assert.equal(badge(m,'streak3').earnedDate,null);
  const complete=go([...two,event(key(0,2),60,1,'delivery-3')],key(0,2));
  assert.equal(complete.attendance.current,1);assert.equal(complete.attendance.currentDays,3);
  assert.equal(badge(complete,'streak3').earnedDate,key(0,2));
  const idle=go([...two,event(key(0,2),60,1,'delivery-3')],key(0,4));
  assert.equal(idle.attendance.currentDays,0);
  assert.equal(badge(idle,'streak7').value,0);
  assert.equal(badge(idle,'streak3').earnedDate,key(0,2));
});

test('locked targets show current cumulative and open-week amounts, not an unreachable historical peak',()=>{
  const e=[event(key(0),90000),event(key(0,2),-2000,0),event(key(1),1000)];
  const m=go(e,key(1,1));
  assert.equal(m.counts.incomeCents,89000);
  assert.equal(badge(m,'tot1k').value,89000);
  assert.equal(badge(m,'week1000').value,1000);
  assert.equal(badge(m,'week800').earnedDate,key(0));
});

test('PBs preserve all tied days/ranges and distinguish rounded rates from exact evidence',()=>{
  const e=[...week(0),...week(1),...week(3),...week(4)];
  const s=[shift(key(0),9999,9,240),shift(key(0,1),40000,2,239),
    shift(key(0,2),15000,9,360),shift(key(0,3),20000,6,480),shift(key(0,4),40000,2,null)];
  const before=go(e.slice(0,1),key(0),s.slice(0,1));
  assert.equal(pb(before,'hour').value,2500,'display may round');
  assert.equal(badge(before,'hr25').earnedDate,null,'$24.9975 does not qualify for $25');
  const m=go(e,key(4,5),s);
  assert.equal(m.counts.eligibleShifts,3); assert.equal(m.counts.eligibleAt25,2);
  assert.equal(badge(m,'hr25').earnedDate,key(0,2));
  assert.deepEqual(pb(m,'hour').dates,[key(0,2),key(0,3)]);
  assert.deepEqual(pb(m,'shiftIncome').dates,[key(0,1),key(0,4)]);
  assert.deepEqual(pb(m,'shiftOrders').dates,[key(0),key(0,2)]);
  assert.deepEqual(pb(m,'weekIncome').dates,[key(0),key(1),key(3),key(4)]);
  assert.deepEqual(pb(m,'weekStreak').dates,[key(0),key(3)]);
  assert.deepEqual(m.week.rows[0].ranges,[[key(0),key(1,6)],[key(3),key(4,6)]]);
  assert.equal(m.week.isRecord,false,'tying the PB does not set a new record');
});

test('Monday/Sunday grouping survives changing month, year, and Toronto DST weekends',()=>{
  const days=['2023-12-31','2024-01-01','2024-03-09','2024-03-10','2024-03-11','2024-11-03','2024-11-04'];
  const m=go(days.map(d=>event(d,100,1)), '2024-11-04');
  const by=Object.fromEntries(m.weeks.map(w=>[w.start,w.cents]));
  assert.deepEqual(by,{'2023-12-25':100,'2024-01-01':100,'2024-03-04':200,'2024-03-11':100,'2024-10-28':100,'2024-11-04':100});
  assert.equal(m.counts.weekend,4);assert.equal(m.week.end,'2024-11-10');
});

test('replay is deterministic, input-order independent, and leaves sources and legacy awards untouched',()=>{
  const e=[...week(0),...week(1,120000),event(key(1,4),3,0,'correction-same-day')];
  const s=[shift(key(0),7000,15,240),shift(key(1),7500,10,240)];
  const legacy={hr35:123456789,hr50:'pre-migration',unknownOldId:123,day500:456};
  const frozen=JSON.stringify({e,s,legacy});
  const a=go(e,key(1,5),s,legacy);const b=go([...e].reverse(),key(1,5),[...s].reverse(),legacy);
  assert.deepEqual(a.ledger,b.ledger);assert.deepEqual(a.week,b.week);assert.deepEqual(a.pbs,b.pbs);
  assert.equal(JSON.stringify({e,s,legacy}),frozen);assert.equal(a.legacy.length,2);
  assert.equal(a.ledger.earned.hr35,undefined);assert.equal(a.ledger.earned.day500,undefined);
  assert.deepEqual(a.legacy.map(x=>x.stamp),[123456789,'pre-migration']);
});

test('as-of replay neither pre-awards future records nor loses the present streak to a future week',()=>{
  const logged=[...week(0),...week(1),...week(2),event(key(3),10,1),event(key(3,4),120000,1),...week(8)];
  const m=go(logged,key(3,1),[shift(key(3,4),120000,200,300)]);
  assert.equal(m.week.cents,10);assert.equal(m.week.rows[0].streak,3);assert.equal(m.week.rows[0].count,3);
  assert.equal(badge(m,'week1200').earnedDate,null);assert.equal(m.counts.eligibleShifts,0);assert.equal(badge(m,'shiftOrd50').earnedDate,null);
  assert.ok(m.weeks.every(w=>w.start<=key(3)));assert.deepEqual(pb(m,'weekIncome').dates,[key(0),key(1),key(2)]);
});
