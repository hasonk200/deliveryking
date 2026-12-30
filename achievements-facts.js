/* Delivery King · evidence boundary. Pure; reads its inputs, never adds ledger entries. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.DKFacts = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  const DAY = 86400000, ZONE = 'America/Toronto', REPORT_DAY = '所屬班日_shift_date';
  const START_DATE = '實際日期_actual_start_date', END_DATE = '收工日期_actual_end_date';
  const arr = x => Array.isArray(x) ? x : [];
  const id = x => typeof x === 'string' && x.length > 0 && x.length <= 256 ? x : '';
  const scalar = x => (typeof x === 'number' || (typeof x === 'string' && x.trim() !== '')) && Number.isFinite(Number(x)) ? Number(x) : null;
  const positive = x => {const n = scalar(x); return n !== null && n >= 0 ? n : null;};
  // Convert decimal spellings into integer hundredths before doing any summation.
  function cents(x) {
    if (scalar(x) === null) return null;
    let n = String(x).trim();
    if (!/^[+-]?\d+(?:\.\d*)?$/.test(n)) n = Number(x).toFixed(4);
    const m = /^([+-]?)(\d+)(?:\.(\d*))?$/.exec(n);
    if (!m) return null;
    const whole = Number(m[2]), tail = (m[3] || '').padEnd(3,'0');
    const out = whole*100 + Number(tail.slice(0,2)) + (Number(tail[2])>=5 ? 1 : 0);
    return Number.isSafeInteger(out) ? (m[1]==='-' ? -out : out) : null;
  }
  function validDay(k) {
    if (typeof k !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(k)) return false;
    const n = Date.parse(k+'T12:00:00Z');
    return Number.isFinite(n) && new Date(n).toISOString().slice(0,10) === k;
  }
  const workDay = r => validDay(r?.workDate) ? r.workDate : validDay(r?.date) ? r.date : null;
  function shiftDay(k,n) {if (!validDay(k)||!Number.isInteger(n))return null;
    const t=Date.parse(k+'T12:00:00Z')+n*DAY;return Number.isFinite(t)&&Math.abs(t)<=8640000000000000 ? new Date(t).toISOString().slice(0,10) : null;}
  const monday=k=>validDay(k) ? shiftDay(k,-((new Date(k+'T12:00:00Z').getUTCDay()+6)%7)) : null;
  const torontoFmt = new Intl.DateTimeFormat('en-CA',{timeZone:ZONE,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
  function parts(timestamp) {
    const t=timestamp instanceof Date ? timestamp.valueOf() : typeof timestamp==='number' ? timestamp : typeof timestamp==='string' && /(?:Z|[+-]\d\d:\d\d)$/i.test(timestamp) ? Date.parse(timestamp) : NaN;
    if (!Number.isFinite(t)||Math.abs(t)>8640000000000000) return null;
    const p=Object.fromEntries(torontoFmt.formatToParts(t).map(x=>[x.type,x.value]));
    return {day:p.year+'-'+p.month+'-'+p.day,time:p.hour+':'+p.minute};
  }
  const torontoDay=(t=Date.now())=>parts(t)?.day||null;
  const clock=s=>typeof s==='string'&&/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(s) ? +s.slice(0,2)*60 + +s.slice(3) : null;
  const localTimeCache=new Map();
  function localClock(day,time){
    if(!validDay(day)||clock(time)===null)return null;
    const key=day+' '+time;if(localTimeCache.has(key))return localTimeCache.get(key);
    // The two candidates also model the duplicated hour at fall-back; a skipped spring hour has none.
    const naive=Date.parse(day+'T'+time+':00Z');
    const has=[4,5].some(off=>{const p=parts(naive+off*3600000);return p?.day===day&&p.time===time});
    if(localTimeCache.size>4096)localTimeCache.clear();
    localTimeCache.set(key,has?key:null);return has?key:null;
  }
  function unique(rows,getKey){const out=new Map();for(const row of rows){const k=getKey(row);if(!k)continue;out.set(k,out.has(k)?null:row);}return out;}
  const add=(m,k,v)=>{if(k==null)return;const xs=m.get(k)||[];xs.push(v);m.set(k,xs)};
  const byText=(a,b)=>a<b?-1:a>b?1:0;
  const words=r=>[r?.store,r?.label,r?.type,r?.kind,r?.note].filter(x=>typeof x==='string').join(' ');
  function reimb(r) {
    const typ=String(r?.kind||r?.type||'');
    if(/^(?:reimbursement|expense[_ -]?refund|compensation|報銷|报销|費用償還|no[_ -]?delivery)$/i.test(typ))return true;
    const label=(r?.store||r?.label||'')+'', note=String(r?.note||'');
    const token=/\breimburse(?:ment|d)?s?\b|\bcompensation\b|報銷|报销|等餐補償|等餐补偿|取消補償|无配送补偿|補償款/i;
    return token.test(label)|| (token.test(note) && (r?.orders==null || /(?:\bno (?:delivery|orders?)\b|\b0 orders?\b|沒有配送|冇單|零單|0\s*單)/i.test(note)));
  }
  function excluded(r){
    const kind=String(r?.kind||r?.type||'').replace(/[ _-]/g,'');
    if(/^(?:cash(?:tip|tips)|min(?:imum)?(?:wage|pay)(?:adjustment|topup)?|guarantee(?:topup|adjustment))$/i.test(kind))return true;
    const tag=String(r?.store||r?.label||'').trim();
    if(/^(?:現金小費|现金小费|cash tips?|最低(?:工資|工资|時薪|时薪)(?:保底)?補差|保底補差|補底薪|minimum (?:pay|wage)(?: adjustment| top[- ]up)?|min pay)(?:\s*[:：\-]|$)/i.test(tag))return true;
    return /^(?:cash tip only|現金小費單獨記錄|最低工資保底補差|minimum (?:pay|wage) (?:top[- ]?up|adjustment)(?: only)?)\s*[.!。]?$/i.test(String(r?.note||'').trim());
  }
  function orderCount(r){
    if(!r||excluded(r))return 0;
    const n=positive(r.orders);
    const explicitNonDelivery=/\bno (?:delivery|deliveries|orders?)\b|\b0 orders?\b|沒有配送|沒有送達|冇單|零單|0\s*單/i.test(words(r));
    if(reimb(r) && (/^(?:reimbursement|compensation|expense[_ -]?refund|報銷|报销)$/i.test(String(r.kind||r.type||''))||explicitNonDelivery))return 0;
    if(Number.isSafeInteger(n))return n;
    if(r.orders!=null&&r.orders!=='')return 0;
    return reimb(r)||isSummary(r)?0:1;
  }
  const isSummary=r=>r?.summary===true || /每日快[記记]|(?:全班|全日|每日|平台)彙總|(?:全班|全日|每日|平台)汇总|Claude\s*(?:補數|补数)|daily\s+(?:summary|total)|shift\s+(?:summary|total)/i.test(words(r));
  const weatherWords=new Map(Object.entries({rain:'rain',rainy:'rain','雨':'rain',cold:'cold','冷':'cold','寒冷':'cold',snow:'snow',snowy:'snow','雪':'snow'}));
  function weatherValue(x){return weatherWords.get(String(x).toLowerCase())||null;}
  function noteWeather(str) {
    const out=new Set(); if(typeof str!=='string')return out;
    const rules=[['rain',/\b(?:rain|raining|rainy|rained|downpour|drizzle)\b|(?:落|大|小|微|下|陣|暴)?雨(?!衣|傘|伞|具|靴)/gi],
      ['cold',/\b(?:cold|freezing|frigid)\b(?!\s+(?:food|brew|coffee|drink))|寒冷|寒風|寒流|[凍冻冷](?!飲|饮|麵|面|藏|鏈|凍|静|靜)/gi],
      ['snow',/\b(?:snow|snowed|snowing|snowy|blizzard)\b(?!\s+(?:crab|cone))|雪(?!糕|櫃|柜|藏|耳|碧)/gi]];
    for(const clause of str.toLowerCase().split(/[,;.!?，；。！、\n]|\bbut\b|however|不過|但(?:係|是)?/)){
      for(const [tag,rule] of rules)for(const found of clause.matchAll(rule)){
        const before=clause.slice(0,found.index),after=clause.slice(found.index+found[0].length);
        if(/(?:\b(?:no|not|without|never|didn['’]t|forecast|chance of|maybe)\b|(?:冇|無|无|沒(?:有)?|没(?:有)?|唔|未|不|預報|预计|預計|可能))[^,;.!?，；。！]{0,22}$/i.test(before)||/^(?:衣|具|具備|具备|傘|伞|靴|季限定|機會|机会)/.test(after))continue;
        out.add(tag);
      }
    }
    return out;
  }
  const segmentSig=s=>arr(s?.segs).map(x=>[typeof x?.s==='string'?x.s:null,typeof x?.e==='string'?x.e:null]);
  const sig=x=>JSON.stringify(x);
  function bounds(row) {
    const out=[];let activeDate=row.date,last=null;
    for(const seg of arr(row.segs)){
      if(!seg||typeof seg!=='object'||seg.s==='快記')continue;
      let a,b;
      if(typeof seg.startTs==='number' && typeof seg.endTs==='number' && seg.endTs>seg.startTs){
        const p=parts(seg.startTs),q=parts(seg.endTs);if(!p||!q)continue;a=p.day+' '+p.time;b=q.day+' '+q.time;
      }else{
        if(clock(seg.s)===null)continue;
        if(!validDay(seg.startDate)&&last!==null&&clock(seg.s)<last)activeDate=shiftDay(activeDate,1);
        const first=validDay(seg.startDate)?seg.startDate:activeDate; activeDate=first;last=clock(seg.s);
        a=localClock(first,seg.s);if(!a)continue;
        const end=validDay(seg.endDate)?seg.endDate:clock(seg.e)!==null && seg.e<seg.s?shiftDay(first,1):first;
        b=localClock(end,seg.e);
      }
      out.push([a,b && b>=a ? b : null]);
    }
    return out;
  }
  function reportSources(raw) {
    if(!Array.isArray(raw?.shifts)||!Array.isArray(raw?.app_shift_map)||raw.shifts.length>30000||raw.app_shift_map.length>60000)throw Error('請選擇含 shifts 及 app_shift_map 的 Claude 班次對照 JSON。');
    const byId=unique(raw.shifts,r=>id(r?.shift_id)),out=new Map();
    for(const [sid,s] of byId){
      if(!s||!validDay(s[REPORT_DAY]))continue;
      const first=localClock(s[START_DATE],s.start),last=localClock(s[END_DATE],s.end);
      if(!first||!last||last<=first)continue;
      const trips=[];
      const rows=unique(arr(s.order_rows),t=>(t?.plat==='ue'||t?.plat==='dd')&&(Number.isSafeInteger(t.seq)||id(t.seq)) ? t.plat+':'+t.seq : null);
      for(const [key,row] of rows){
        if(!row||row.tip==null)continue;
        const known=cents(row.tip),n=positive(row.orders);
        if(known===null||known<0||!Number.isSafeInteger(n))continue;
        trips.push({id:'trip:'+sid+':'+key,cents:known,orders:n});
      }
      trips.sort((a,b)=>byText(a.id,b.id));
      const scopeKm=cents(s.uber_km);
      out.set(sid,{id:sid,day:s[REPORT_DAY],start:first,end:last,eligibleMinutes:positive(s.time_min?.online_excl_meal),uberKm100:scopeKm!==null&&scopeKm>=0?scopeKm:null,trips});
    }
    return out;
  }
  function prepareEvidence(report,db){
    const src=reportSources(report),uniqueLocal=unique(arr(db?.shifts),s=>id(s?.id));
    const map=unique(report.app_shift_map,r=>id(r?.app_shift_id));
    const all=new Map(),links=[];
    for(const [appId,row] of map){
      const sourceId=id(row?.matched_claude_shift_id),s=src.get(sourceId);
      if(!row||!s)continue;
      add(all,sourceId,appId);
      const app=uniqueLocal.get(appId),segs=Array.isArray(row.app_segs)?row.app_segs:null;
      if(!app||!segs?.length||!validDay(row.app_date)||row.app_date!==app.date||row[REPORT_DAY]!==s.day||!segs.every(t=>t&&typeof t.s==='string'&&typeof t.e==='string'))continue;
      if(sig(segmentSig(app))!==sig(segs.map(t=>[t.s,t.e])))continue;
      const start=row.app_start,end=row.app_end;
      if(typeof start!=='string'||typeof end!=='string'||!localClock(start.slice(0,10),start.slice(11))||!localClock(end.slice(0,10),end.slice(11))||start!==app.date+' '+segs[0].s||end.slice(11)!==segs.at(-1).e||end<=start||!(positive(row.overlap_min)>0)||start>=s.end||end<=s.start)continue;
      const intervals=bounds(app);
      if(!intervals.some(([a,b])=>b&&a<s.end&&b>s.start))continue;
      links.push({appId,sourceId,date:app.date,segs:segmentSig(app),ranges:intervals,km100AtLink:cents(app.km),onlineAtLink:positive(app.onlineMin),
        onlineInReport:positive(row.app_onlineMin)});
    }
    links.sort((a,b)=>byText(a.appId,b.appId));
    const referenced=new Set(links.map(l=>l.sourceId));
    const sources=Array.from(src.values()).filter(s=>referenced.has(s.id)).map(s=>({...s,appIds:all.get(s.id).slice().sort()})).sort((a,b)=>byText(a.id,b.id));
    return {version:1,sources,links};
  }
  function preparedLinks(e,rows){
    const valid=new Map(),bindings=new Map(),checked=new Map();if(e?.version!==1)return {valid,bindings,checked};
    const src=unique(arr(e.sources),s=>id(s?.id)),app=unique(rows,s=>id(s?.id));
    for(const [aid,l] of unique(arr(e.links),x=>id(x?.appId))){
      if(!l)continue;
      const s=src.get(l.sourceId),a=app.get(aid);
      if(!s||!a||a.date!==l.date||!validDay(l.date)||sig(l.segs)!==sig(segmentSig(a))||!arr(s.appIds).includes(aid)||
        !validDay(s.day)||typeof s.start!=='string'||typeof s.end!=='string'||
        !localClock(s.start.slice(0,10),s.start.slice(11))||!localClock(s.end.slice(0,10),s.end.slice(11))||s.start>=s.end)continue;
      if(l.ranges && sig(bounds(a))!==sig(l.ranges))continue;
      valid.set(s.id,s);bindings.set(aid,s.id);checked.set(aid,l);
    }
    return {valid,bindings,checked};
  }
  function appNetMinutes(s){
    const direct=s?.time_min?.online_excl_meal ?? s?.onlineExclMealMin ?? s?.onlineMinExclMeal;
    if(direct!=null)return positive(direct);
    const online=positive(s?.onlineMin),meal=positive(s?.mealMin);
    // A generic break may be a rest, and a quick total is not proof of what was excluded.
    if(online!==null&&meal!==null&&meal<=online && (s.onlineExcludesSleep===true || s.sleepMin===0))return online-meal;
    return null;
  }
  function directEvidenceKey(s) {
    const evidence=s?.workDateEvidence;
    if(s?.workDateSource!=='claude-map'||!evidence)return null;
    const from=localClock(evidence.startDate,evidence.start),to=localClock(evidence.endDate,evidence.end);
    return from && to && from<to ? from+'/'+to : null;
  }
  function oneTip(out,rowId,amount,orders){
    if(!id(rowId)|| !Number.isSafeInteger(amount)||amount<0||!Number.isSafeInteger(orders)||orders<1)return;
    if(!out.has(rowId))out.set(rowId,{id:rowId,cents:amount,orders});
  }
  function distance(group){
    const source=group.src,known=Number.isSafeInteger(source?.uberKm100)&&source.uberKm100>=0 ? source.uberKm100:null;
    const allRows=group.parts;
    const ledger=new Map();
    for(const row of allRows){
      const v=cents(row.km);if(v===null||v<=0)continue;
      const ref=id(row.kmSourceId)||id(row.kmEvidence?.id)||id(row.distanceSourceId);
      const key=ref?'specified:'+ref:'app:'+row.id;
      if(ledger.has(key)){if(ledger.get(key)!==v)ledger.set(key,null);}
      else ledger.set(key,v);
    }
    const values=[...ledger.values()].filter(n=>n!==null);
    let base=values.reduce((a,b)=>a+b,0), scope=base?'recorded':null;
    if(known!==null){
      // RUNLOG splits may hold a single full-shift figure, separate leg figures,
      // or copies of the same imported total. Never sum the total and its parts.
      if(!base || base===known || (known>0 && values.includes(known))){
        base=known;scope='uber';
      }
    }
    const inferred=allRows.some(s=>/\buber\b/i.test(String(s.kmScope||s.kmSource||''))||
      /(?:Claude|Uber).{0,15}(?:里程|公里)|(?:里程|公里).{0,15}Uber/i.test(String(s.note||'')));
    if(!scope&&inferred)scope='uber';
    if(scope==='recorded'&&inferred)scope='uber';
    const extra=new Map();
    for(const ev of group.rows){
      const r=ev.raw;if(isSummary(r))continue;
      const v=cents(r.miles ?? r.km);if(v===null||v<=0)continue;
      const key=id(r.kmSourceId)||id(r.kmEvidence?.id)||id(r.distanceSourceId)||ev.recordId;
      if(!key||ledger.has('specified:'+key))continue;
      if(scope==='recorded')continue;
      if(scope==='uber'&&(!ev.platform||ev.platform==='ue'||ev.platform==='uber'))continue;
      if(extra.has(key)){if(extra.get(key)!==v)extra.set(key,null);}
      else extra.set(key,v);
    }
    const extraKm=[...extra.values()].reduce((a,b)=>a+(b||0),0);
    return {km100:base||extraKm||known===0 ? base+extraKm : null,kmScope:extraKm?(scope==='uber'?'mixed':'recorded'):scope};
  }
  // Group only native continuations with an unambiguous, closed timeline. An
  // explicit source or physical shift keeps its own evidence and grouping rules.
  function continuationRoots(ids,bindings) {
    const roots=new Map(),children=new Map();
    for(const row of ids.values()){
      if(row&&id(row.continuationOf))add(children,row.continuationOf,row);
    }
    function span(row){
      if(!validDay(row.date)||!workDay(row)||bindings.has(row.id)||id(row.physicalShiftId)||
          id(row.actualShiftId)||directEvidenceKey(row))return null;
      const segs=arr(row.segs).filter(x=>x?.s!=='快記');
      if(!segs.length||segs.some(x=>!Number.isSafeInteger(x?.startTs)||!Number.isSafeInteger(x?.endTs)||
          x.startTs>=x.endTs||!parts(x.startTs)||!parts(x.endTs)))return null;
      segs.sort((a,b)=>a.startTs-b.startTs);
      if(segs.some((x,i)=>i&&x.startTs<segs[i-1].endTs))return null;
      return {start:segs[0].startTs,end:segs.at(-1).endTs};
    }
    for(const root of ids.values()){
      if(!root||root.continuationOf||!children.has(root.id))continue;
      const chain=[root];
      let previous=span(root);
      while(previous&&children.has(chain.at(-1).id)){
        const next=children.get(chain.at(-1).id);
        if(next.length!==1){previous=null;break;}
        const row=next[0],current=span(row);
        if(!current||workDay(row)!==workDay(root)||current.start<previous.end||
            current.start-previous.end>12*3600000){previous=null;break;}
        chain.push(row);
        previous=current;
      }
      // Every row has at most one predecessor. Cycles cannot be reached from a root.
      if(previous)for(const row of chain)roots.set(row.id,root.id);
    }
    return roots;
  }
  const matchedCut=(s)=>s?.workDayManual===true;
  function facts(db, report) {
    // A repeated identical stable ID is one source fact. A conflicting stable ID
    // is unresolved and is withheld rather than arbitrarily choosing a winner.
    // This is a derived view only: keep all raw backups and app arrays intact.
    const dedup=(raw)=>{
      const all=arr(raw),byId=new Map(),copy=[],seen=new Set();let repeated=0,conflicts=0;
      function canonical(v){return Array.isArray(v)?v.map(canonical):v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,canonical(v[k])])):v;}
      for(const row of all){const key=id(row?.id);if(!key)continue;const old=byId.get(key);
        if(old===undefined){byId.set(key,row);continue;}
        if(old===null)continue;
        if(sig(canonical(old))===sig(canonical(row))){repeated++;continue;}
        byId.set(key,null);conflicts++;
      }
      for(const row of all){const key=id(row?.id);if(!key){copy.push(row);continue;}
        if(!seen.has(key)&&byId.get(key)!==null){seen.add(key);copy.push(row);}
      }
      return {copy,repeated,conflicts};
    };
    const a=dedup(db?.shifts),d=dedup(db?.deliveries),app=a.copy,ledger=d.copy;
    let p=report || (db?.achievementEvidence?.version===1 ? db.achievementEvidence : null);
    if(report && !Array.isArray(p.sources))p=prepareEvidence(p,{shifts:app});
    const {valid,bindings,checked}=preparedLinks(p,app);
    const groups=new Map(),byApp=new Map(),byDay=new Map(),byPhysical=new Map();
    const quality={matchedSources:valid.size,matchedAppShifts:bindings.size,unassignedDeliveries:0,ambiguousDeliveries:0,invalidDates:0,
      repeatedShifts:a.repeated,repeatedDeliveries:d.repeated,conflictingShifts:a.conflicts,conflictingDeliveries:d.conflicts,unverifiedCustomerTipShifts:0,
      missingMinutes:0,missingStarts:0,missingCustomerTips:0,sourceTripSplits:0,partialSources:0,revisedTimers:0,revisedDistance:0,invalidMoney:0,missingDistance:0,orphanEvidence:0};
    const platforms=arr(db?.platforms).filter(p=>id(p?.id)).map(p=>({id:p.id,name:typeof p.name==='string'?p.name:p.id}));
    function group(key){
      if(!groups.has(key))groups.set(key,{id:key,parts:[],rows:[],appIds:[],ranges:[],days:new Set(),day:null,src:null,linked:true,complete:true,unassigned:false});
      return groups.get(key);
    }
    let anonymous=0;
    const ids=unique(app,s=>id(s?.id));
    const roots=continuationRoots(ids,bindings);
    for(const row of app){
      if(!row||!workDay(row)){quality.invalidDates++;continue}
      const aid=id(row.id),uniqueId=aid&&ids.get(aid)===row, sid=uniqueId?bindings.get(aid):null;
      const physical=id(row.physicalShiftId)||id(row.actualShiftId);
      const proof=directEvidenceKey(row);
      const key=sid?'source:'+sid:physical?'physical:'+physical:proof?'clock:'+proof:uniqueId?'app:'+(roots.get(aid)||aid):'local:'+workDay(row)+':'+(++anonymous);
      const g=group(key);g.parts.push(row);g.days.add(workDay(row));g.ranges.push(...bounds(row));
      if(uniqueId){g.appIds.push(aid);byApp.set(aid,g);}
      if(physical)byPhysical.set(physical,g);
      if(sid){g.src=valid.get(sid);byPhysical.set(sid,g);}
    }
    for(const g of groups.values()){
      const manual=[...new Set(g.parts.filter(matchedCut).map(workDay))];
      const days=[...g.days].sort();
      g.day=manual.length===1?manual[0]:days.length===1?days[0]:g.src&&g.days.has(g.src.day)?g.src.day:days[0];
      if(manual.length>1||(!manual.length&&days.length>1&&(!g.src||!g.days.has(g.src.day))))g.complete=false;
      if(g.src&&!arr(g.src.appIds).every(k=>bindings.get(k)===g.src.id)){g.complete=false;quality.partialSources++}
      for(const day of days)add(byDay,day,g);
    }
    const events=[];
    for(let index=0; index<ledger.length;index++){
      const row=ledger[index];if(!row||excluded(row))continue;
      const day=workDay(row);if(!day){quality.invalidDates++;continue;}
      const pC=cents(row.pay),tC=cents(row.tip);
      const validMoney=(row.pay==null||row.pay===''||pC!==null)&&(row.tip==null||row.tip===''||tC!==null);
      if(!validMoney)quality.invalidMoney++;
      const platform=id(row.platform)||null;
      const recordId=id(row.id)||'legacy:'+day+':'+index;
      const orders=orderCount(row),incomeCents=(pC||0)+(tC||0);
      const ev={day,recordId,platform,orders,incomeCents,tipCents:tC||0,tipKnown:tC!==null,km100:null};
      events.push(ev);
      const ref=id(row.shiftId)||id(row.physicalShiftId)||id(row.actualShiftId);
      let g=ref?byApp.get(ref)||byPhysical.get(ref):null;
      const candidates=byDay.get(day)||[];
      if(!g&&!ref){
        // Time evidence takes precedence over a day label. Ambiguous same-day
        // quick summaries never get split across arbitrary shifts.
        const t=localClock(row.date,row.time),matches=t?candidates.filter(x=>x.ranges.some(([a,b])=>b&&a<=t&&t<=b)):[];
        if(matches.length===1)g=matches[0];
        else if(!matches.length&&candidates.length===1)g=candidates[0];
      }
      if(!g){
        if(candidates.length>1||ref){quality.ambiguousDeliveries++;for(const host of candidates)host.complete=false;}
        quality.unassignedDeliveries++;
        g=group('unlinked:'+day);g.unassigned=true;g.linked=false;g.complete=false;g.day=day;
      }
      if(!validMoney || (row.workDayManual===true && g.linked && g.day!==day))g.complete=false;
      g.rows.push({...ev,raw:row});
    }
    const shifts=[];
    for(const g of groups.values()){
      let orders=0,incomeCents=0,tipCents=0;const platformOrders=Object.create(null),platformIncomeCents=Object.create(null);
      const tags=new Set(),explicit=g.parts.some(s=>Array.isArray(s.weatherTags));
      for(const part of g.parts){
        if(explicit){for(const t of arr(part.weatherTags)){const v=weatherValue(t);if(v)tags.add(v);}}
        else for(const t of noteWeather(part.note))tags.add(t);
      }
      const tips=new Map(),tripIds=new Map();
      const sourceComplete=g.src && arr(g.src.appIds).every(k=>bindings.get(k)===g.src.id);
      // Do not award full-shift thresholds from only a fragment of an imported match.
      // Trip proof is separate from earnings: a source never writes or adds to revenue.
      if(sourceComplete){
        const uniqueTips=unique(arr(g.src.trips),x=>id(x?.id));
        for(const [k,t] of uniqueTips){
          if(!t || !Number.isSafeInteger(t.cents) || t.cents<0 || !Number.isSafeInteger(t.orders) || t.orders<0)continue;
          quality.sourceTripSplits++;
          if(t.orders>0){oneTip(tripIds,k,t.cents,t.orders);if(t.orders===1)oneTip(tips,k,t.cents,1);}
        }
      }
      for(const row of g.rows){
        orders+=row.orders;incomeCents+=row.incomeCents;tipCents+=row.tipCents;
        if(row.platform){platformOrders[row.platform]=(platformOrders[row.platform]||0)+row.orders;
          platformIncomeCents[row.platform]=(platformIncomeCents[row.platform]||0)+row.incomeCents;}
        if(!explicit)for(const t of noteWeather(row.raw.note))tags.add(t);
        const r=row.raw;
        if(row.orders<=0||!row.tipKnown||isSummary(r)||reimb(r))continue;
        const sourceTripId=id(r.tipSourceId)||id(r.tripEvidenceId);
        const key=sourceTripId||'delivery:'+row.recordId;
        oneTip(tripIds,key,row.tipCents,row.orders);
        if(row.orders===1)oneTip(tips,key,row.tipCents,1);
      }
      const srcStart=sourceComplete?g.src.start:null;
      const legacyInterval=g.parts.map(directEvidenceKey).filter(Boolean).sort()[0];
      const first=g.src&&!sourceComplete?null:srcStart||legacyInterval?.split('/')[0]||g.ranges.map(x=>x[0]).filter(Boolean).sort()[0]||null;
      const startMinute=first?clock(first.slice(11)):null;
      const times=g.parts.map(appNetMinutes);
      const changedTimer=sourceComplete&&g.parts.some(r=>{const l=checked.get(r.id);return l &&
        (Object.hasOwn(l,'onlineAtLink')&&positive(r.onlineMin)!==l.onlineAtLink || l.onlineInReport!=null&&positive(r.onlineMin)!==l.onlineInReport)});
      const changedKm=sourceComplete&&g.parts.some(r=>{const l=checked.get(r.id);return l&&Object.hasOwn(l,'km100AtLink')&&cents(r.km)!==l.km100AtLink;});
      if(changedTimer)quality.revisedTimers++;
      if(changedKm)quality.revisedDistance++;
      let eligibleMinutes=sourceComplete&&!changedTimer?positive(g.src.eligibleMinutes):null;
      if(eligibleMinutes===null&&times.length&&times.every(v=>v!==null))eligibleMinutes=times.reduce((a,b)=>a+b,0);
      const dist=distance((sourceComplete&&!changedKm)||!g.src?g:{...g,src:null});
      if(!g.unassigned){
        if(eligibleMinutes===null)quality.missingMinutes++;
        if(startMinute===null)quality.missingStarts++;
        if(dist.km100===null)quality.missingDistance++;
      }
      if(!tips.size&&orders>0)quality.missingCustomerTips++;
      if(tips.size<orders)quality.unverifiedCustomerTipShifts++;
      shifts.push({id:g.id,sourceId:g.src?.id||null,sourceLabel:g.src?'Claude 對照':g.unassigned?'未配對單據':'RUNLOG',appIds:g.appIds.slice().sort(),day:g.day,orders,incomeCents,tipCents,platformOrders,platformIncomeCents,
        ...dist,eligibleMinutes,startMinute,startLocal:first,weather:g.linked?[...tags].sort():[],customerTips:[...tips.values()].sort((a,b)=>byText(a.id,b.id)),
        tripTips:[...tripIds.values()].sort((a,b)=>byText(a.id,b.id)),completeIncome:g.complete&&g.rows.length>0,shiftLinked:g.linked,
        evidenceDay:g.src?.day||null,customerTipCoverage:orders>0&&tips.size>=orders?'complete':tips.size?'partial':'unknown'});
    }
    shifts.sort((a,b)=>byText(a.day,b.day)||byText(a.startLocal||'',b.startLocal||'')||byText(a.id,b.id));
    events.sort((a,b)=>byText(a.day,b.day)||byText(a.recordId,b.recordId));
    quality.partialCustomerTips=Math.max(0,quality.unverifiedCustomerTipShifts-quality.missingCustomerTips);
    quality.orphanEvidence=Math.max(0,arr(p?.sources).length-valid.size);
    return {events,shifts,quality,platforms};
  }
  // Independent, read-only view for reconciling the source cohort. NEVER merge
  // this reference ledger into RUNLOG, never substitute its earnings for app rows.
  function reportReference(report){
    const src=reportSources(report), rawById=unique(report.shifts,r=>id(r?.shift_id));
    const db={deliveries:[],shifts:[],platforms:[{id:'ue',name:'Uber Eats'},{id:'dd',name:'DoorDash'}]};
    const localMap=[];
    for(const [sid,s] of src){
      const r=rawById.get(sid),aid='reference:'+sid;
      const segs=[{s:r.start,e:r.end,startDate:r[START_DATE],endDate:r[END_DATE]}];
      db.shifts.push({id:aid,date:r[START_DATE],workDate:s.day,segs,km:r.uber_km,kmScope:'uber'});
      const split=cents(r.uber_fare_tip_split_known?.tip)||0;
      for(const [platform,pay,amount,orders] of [
        ['ue',cents(r.revenue?.uber),split,r.orders?.uber],
        ['dd',(cents(r.revenue?.doordash)||0)+(cents(r.revenue?.reimbursement)||0),0,r.orders?.doordash]]){
        if(pay===null||!Number.isSafeInteger(orders))continue;
        db.deliveries.push({id:aid+':'+platform,date:s.day,workDate:s.day,shiftId:aid,platform,orders,pay:(pay-amount)/100,tip:amount/100,summary:true});
      }
      localMap.push({app_shift_id:aid,matched_claude_shift_id:sid,app_date:r[START_DATE],app_segs:segs,app_start:s.start,app_end:s.end,
        overlap_min:1,[REPORT_DAY]:s.day});
    }
    return facts(db,{shifts:report.shifts,app_shift_map:localMap});
  }
  return {facts,prepareEvidence,reportReference,orderCount,torontoDay,monday,shiftDay,validDay};
});
