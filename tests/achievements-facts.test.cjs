'use strict';
// Synthetic inputs only. The original ledger must never appear in this repository.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const F = require('../achievements-facts.js');
const W='所屬班日_shift_date',S='實際日期_actual_start_date',E='收工日期_actual_end_date';
const baseDay='2025-02-03';
const shift=(id='A',date=baseDay,s='22:10',e='02:40')=>({id,date,workDate:baseDay,segs:[{s,e}],onlineMin:270,km:0});
const del=(i,add={})=>({id:'d'+i,date:baseDay,workDate:baseDay,platform:'ue',pay:5.10,tip:1.01,orders:1,...add});
const app=(shifts=[],deliveries=[])=>({shifts,deliveries,platforms:[{id:'ue',name:'Uber Eats'},{id:'dd',name:'DoorDash'}],achievements:{old:100}});
function evidence(apps, spec={}) {
  const source={shift_id:'source-A',[W]:baseDay,[S]:baseDay,[E]:F.shiftDay(baseDay,1),start:'22:10',end:'02:40',time_min:{online_excl_meal:250},uber_km:12,
    revenue:{uber:12,doordash:6,reimbursement:2,total:20},orders:{uber:2,doordash:1,total:3},order_rows:[],...spec};
  return {shifts:[source],app_shift_map:apps.map(a=>{const aStart=a.date+' '+a.segs[0].s;const e=a.segs.at(-1).e;
    return {app_shift_id:a.id,matched_claude_shift_id:source.shift_id,[W]:source[W],app_date:a.date,app_segs:a.segs.map(g=>({s:g.s,e:g.e})),
      app_start:aStart,app_end:(e<a.segs[0].s?F.shiftDay(a.date,1):a.date)+' '+e,overlap_min:60,app_onlineMin:a.onlineMin};})};
}
test('calendar is Toronto civil time: day labels are not UTC midnight and are DST-safe',()=>{
  assert.equal(F.torontoDay(Date.parse('2025-03-10T03:50:00Z')),'2025-03-09');
  assert.equal(F.torontoDay(Date.parse('2025-03-10T04:05:00Z')),'2025-03-10');
  assert.equal(F.monday('2025-03-09'),'2025-03-03');
  assert.equal(F.shiftDay('2025-11-01',2),'2025-11-03');
  assert.ok(!F.validDay('2025-02-29'));assert.ok(F.validDay('2024-02-29'));
  const make=(day,clock)=>{const s={...shift('clock',day,clock,'05:00'),workDate:day};return F.facts(app([s])).shifts[0];};
  assert.equal(make('2025-03-09','02:15').startMinute,null);
  assert.equal(make('2025-11-02','01:30').startMinute,90);
  const s=shift();s.date='2025-07-03';s.workDate='2025-07-02';s.segs=[{s:'02:20',e:'06:00',startTs:Date.parse('2025-07-03T06:20Z'),endTs:Date.parse('2025-07-03T10:00Z')}];
  const a=F.facts(app([s],[del(1,{date:s.date,workDate:s.workDate,shiftId:s.id})]));
  assert.equal(a.shifts[0].startMinute,140);assert.equal(a.events[0].day,'2025-07-02');
});
test('old order defaults preserve individual deliveries but reimbursements and unsupported extras add no orders',()=>{
  assert.equal(F.orderCount({note:'',store:'Neighbourhood Pizza'}),1);
  assert.equal(F.orderCount({note:'DoorDash reimbursement',store:'Other'}),0);
  assert.equal(F.orderCount({kind:'reimbursement',orders:1}),0);
  assert.equal(F.orderCount({store:'快記',summary:true}),0);
  assert.equal(F.orderCount({orders:'2',note:'fee reimbursement included on this route'}),2);
  assert.equal(F.orderCount({kind:'cash_tip',orders:0,tip:100}),0);
  const a=F.facts(app([],[
    del(1,{kind:'cash_tip',tip:80}),del(2,{type:'minimum_pay_adjustment',pay:60}),
    del(3,{orders:undefined,note:'DoorDash reimbursement',pay:2.22,tip:0}),del(4,{pay:4.11,tip:0.30,orders:undefined}),
    del(5,{pay:'2.329',tip:'0.195',orders:0})
  ]));
  assert.equal(a.events.reduce((n,d)=>n+d.incomeCents,0),916);assert.equal(a.events.reduce((n,d)=>n+d.orders,0),1);
});
test('report evidence cannot inject earnings, quick total is not a customer, only one-drop tips verified',()=>{
  const s=shift(),db=app([s],[del(1,{shiftId:s.id,orders:3,pay:12,tip:35,summary:true}),del(2,{shiftId:s.id,orders:1,pay:2,tip:7,store:'Claude補數'})]);
  const r=evidence([s],{order_rows:[{plat:'ue',seq:1,orders:3,tip:23},{plat:'ue',seq:2,orders:1,tip:16.07},{plat:'ue',seq:3,orders:0,tip:0}]});
  const before=JSON.stringify(db),raw=JSON.stringify(r),p=F.prepareEvidence(r,db);
  assert.deepEqual([p.sources.length,p.links.length],[1,1]);
  const f=F.facts(db,p),row=f.shifts[0];
  assert.deepEqual(f,F.facts({...db,achievementEvidence:JSON.parse(JSON.stringify(p))}));
  assert.equal(f.events.length,2);assert.equal(f.events.reduce((n,x)=>n+x.incomeCents,0),5600);
  assert.equal(f.events.reduce((n,x)=>n+x.tipCents,0),4200);
  assert.equal(f.quality.sourceTripSplits,3);
  assert.deepEqual(row.customerTips.map(t=>t.cents),[1607]);assert.deepEqual(row.tripTips.map(t=>t.cents),[2300,1607]);
  assert.equal(before,JSON.stringify(db));assert.equal(raw,JSON.stringify(r));
  assert.equal(F.prepareEvidence(r,app()).sources.length,0);
  assert.deepEqual(F.facts(app(),r).events,[]);
});
test('match physical shift across multiple app fragments, using only one first start, one quota of km, and one meal clock',()=>{
  const a=shift('a',baseDay,'22:10','23:59'),b=shift('b',F.shiftDay(baseDay,1),'00:00','02:40');
  a.km=12;b.km=12;a.weatherTags=['rain'];b.note='落雨';
  a.onlineMin=109;b.onlineMin=160;
  const db=app([b,a],[del(1,{shiftId:'a',platform:'ue'}),del(2,{shiftId:'b',platform:'dd'})]),r=evidence([a,b]);
  const c=F.facts(db,r);assert.equal(c.shifts.length,1);const s=c.shifts[0];
  assert.equal(s.startMinute,1330);assert.equal(s.km100,1200);assert.equal(s.kmScope,'uber');
  assert.equal(s.eligibleMinutes,250);assert.deepEqual(s.weather,['rain']);
  assert.deepEqual({...s.platformOrders},{ue:1,dd:1});assert.equal(s.orders,2);
  assert.deepEqual(F.facts(app([b,a],db.deliveries),r),F.facts(app([a,b],db.deliveries),r));
  const incomplete=F.facts(app([a],[del(1,{shiftId:'a'})]),r);
  assert.equal(incomplete.quality.partialSources,1);assert.equal(incomplete.shifts[0].completeIncome,false);
  assert.equal(incomplete.shifts[0].eligibleMinutes,null);assert.equal(incomplete.shifts[0].startMinute,null);
});
test('source integrity rejects changed underlying timing, does not reject an explicit workDate relabel, and revalidates edits',()=>{
  const s=shift(),db=app([s],[del(1,{shiftId:s.id})]),r=evidence([s]),p=F.prepareEvidence(r,db);
  assert.equal(p.links.length,1);
  let replaced=structuredClone(db);replaced.shifts[0].segs[0].s='23:00';
  assert.equal(F.facts(replaced,p).quality.matchedSources,0);
  replaced=structuredClone(db);replaced.shifts[0].segs[0].startDate=F.shiftDay(baseDay,-1);
  assert.equal(F.facts(replaced,p).quality.matchedSources,0);
  replaced=structuredClone(db);replaced.shifts[0].workDate='2025-02-02';replaced.shifts[0].workDayManual=true;
  assert.equal(F.facts(replaced,p).quality.matchedSources,1);
  replaced=structuredClone(db);replaced.shifts[0].onlineMin=100;
  assert.equal(F.facts(replaced,p).shifts[0].eligibleMinutes,null);
  replaced=structuredClone(db);replaced.shifts[0].km=9;
  assert.equal(F.facts(replaced,p).shifts[0].km100,900);
  const bad=structuredClone(r);bad.app_shift_map[0].app_date='2040-03-04';assert.equal(F.prepareEvidence(bad,db).sources.length,0);
  assert.throws(()=>F.prepareEvidence({bad:true},db));
});
test('never guess which of two same-day shifts earned an unlinked quick total; exact time and explicit ID do disambiguate',()=>{
  const a=shift('one',baseDay,'08:00','11:00'),b=shift('two',baseDay,'17:00','21:00');
  const d1=del(1,{time:'19:00',orders:2}),d2=del(2,{shiftId:'one',orders:3}),d3=del(3,{summary:true,orders:5});
  const g=F.facts(app([a,b],[d1,d2,d3]));
  assert.equal(g.shifts.find(s=>s.appIds.includes('one')).orders,3);assert.equal(g.shifts.find(s=>s.appIds.includes('two')).orders,2);
  assert.equal(g.quality.ambiguousDeliveries,1);assert.equal(g.shifts.find(s=>!s.shiftLinked).orders,5);
  assert.equal(g.shifts.filter(s=>s.completeIncome).length,0);
  assert.equal(g.events.reduce((n,x)=>n+x.orders,0),10);
});
test('untimed quick entries cannot earn time-of-day; generic breaks and waiting are not meals',()=>{
  const s=shift();s.segs=[{s:'快記',e:''}];s.onlineMin=510;s.waitMin=80;s.breakMin=40;
  const db=app([s],[del(1,{shiftId:s.id})]);let k=F.facts(db).shifts[0];
  assert.equal(k.startMinute,null);assert.equal(k.eligibleMinutes,null);
  s.onlineExclMealMin=470;k=F.facts(db).shifts[0];assert.equal(k.eligibleMinutes,470);
  delete s.onlineExclMealMin;s.mealMin=25;s.onlineExcludesSleep=true;
  assert.equal(F.facts(db).shifts[0].eligibleMinutes,485);
});
test('independent distance and legacy weather are conservative; manual empty tags explicitly suppress hints',()=>{
  const s=shift();s.note='冇落雨，但好凍。no snow';s.km=10;
  const items=[del(1,{note:'raincoat',miles:3}),del(2,{note:'cold brew ready',miles:2})];
  let a=F.facts(app([s],items)).shifts[0];
  assert.deepEqual(a.weather,['cold']);assert.equal(a.km100,1000);
  s.weatherTags=[];a=F.facts(app([s],items)).shifts[0];assert.deepEqual(a.weather,[]);
  s.weatherTags=['rain','snow','snow'];s.km=0;items[1].kmSourceId='shared';items[0].kmSourceId='shared';items[0].miles=2;
  a=F.facts(app([s],items)).shifts[0];assert.deepEqual(a.weather,['rain','snow']);assert.equal(a.km100,200);
});
test('partial and overlapping app kilometres never sum a full source value and its fragments',()=>{
  const a=shift('a',baseDay,'22:10','23:59'),b=shift('b',F.shiftDay(baseDay,1),'00:00','02:40');
  a.km=5;b.km=7;const d=app([a,b],[]),r=evidence([a,b]);assert.equal(F.facts(d,r).shifts[0].km100,1200);
  a.km=12;b.km=0;assert.equal(F.facts(d,r).shifts[0].km100,1200);
  // With only verified Uber coverage, clearly independent non-Uber trip distance can add.
  d.deliveries=[del(1,{shiftId:'a',platform:'dd',miles:1.25,kmSourceId:'dd-trip'}),del(2,{shiftId:'a',platform:'ue',miles:2})];
  assert.equal(F.facts(d,r).shifts[0].km100,1325);
});
test('read-only reference cohort includes explicit reimbursement, not cash tips, and cannot mutate the app',()=>{
  const a=shift(),r=evidence([a],{revenue:{uber:20,doordash:30,reimbursement:2.10,total:52.10,cash_tips:100,total_incl_cash:152.10}});
  const ref=F.reportReference(r);assert.equal(ref.events.reduce((t,e)=>t+e.incomeCents,0),5210);
  assert.equal(ref.shifts.length,1);assert.equal(ref.shifts[0].eligibleMinutes,250);assert.equal(ref.events.reduce((t,e)=>t+e.orders,0),3);
});

test('same stable ID is counted once without removing the original; conflicting evidence stays unresolved',()=>{
  const row=del(1),s=shift(),db=app([s,structuredClone(s)],[row,structuredClone(row)]);
  let f=F.facts(db);assert.equal(f.events.length,1);assert.equal(f.shifts.length,1);
  assert.equal(f.quality.repeatedDeliveries,1);assert.equal(f.quality.repeatedShifts,1);
  assert.equal(db.deliveries.length,2);db.deliveries[1].pay=99;f=F.facts(db);
  assert.equal(f.quality.conflictingDeliveries,1);assert.equal(f.events.length,0);
  db.achievementEvidence={version:87,unrelated:true};assert.doesNotThrow(()=>F.facts(db));
});
test('full source amount plus overlapping fragment is not double-counted and no financial history is created',()=>{
  const a=shift('a',baseDay,'22:10','23:59'),b=shift('b',F.shiftDay(baseDay,1),'00:00','02:40');
  a.km=12;b.km=4.25;const f=F.facts(app([a,b],[]),evidence([a,b]));
  assert.equal(f.shifts[0].km100,1200);assert.equal(f.events.length,0);
});
