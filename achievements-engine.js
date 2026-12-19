/* Pure historical replay. Currency and distance are integers; no storage, browser locale or I/O. */
(function(root,factory){
  if(typeof module==='object'&&module.exports)module.exports=factory(require('./achievements-facts.js'),require('./achievements-catalog.js'));
  else root.DKAchievements=factory(root.DKFacts,root.DKCatalog);
})(typeof globalThis==='object'?globalThis:this,function(F,C){
  'use strict';
  const VERSION='verified-1', LEVELS=[80000,100000,120000];
  const n=v=>Number.isFinite(v)?v:0, text=v=>typeof v==='string'?v:'', usd=v=>'$'+(v/100).toLocaleString('en-CA',{minimumFractionDigits:2,maximumFractionDigits:2});
  const evidence=(day,label,id)=>({day,label,...(id==null||id===''?{}:{id:String(id)})});
  const unique=a=>Array.from(new Set(a)), mapGet=(m,k,init)=>{if(!m.has(k))m.set(k,init());return m.get(k)};
  const firstDay=(a,b)=>a<b?-1:a>b?1:0;
  const keyDay=(r)=>F.validDay(r.day);
  const sortedRows=(a)=>[...a].filter(keyDay).sort((a,b)=>firstDay(a.day,b.day)||firstDay(text(a.id||a.recordId),text(b.id||b.recordId)));
  const isWeekend=d=>{const day=new Date(d+'T12:00:00Z').getUTCDay();return day===0||day===6};
  function weekMetadata(w,prevBest){
    const tier=LEVELS.filter(t=>w.cents>=t).length;
    return {start:w.start,end:F.shiftDay(w.start,6),cents:w.cents,tier,days:w.dayKeys.slice(),countDays:w.activeDays,firstHits:w.firstHits.map((d,i)=>w.cents>=LEVELS[i]?d:null),isRecord:w.cents>prevBest,overCents:Math.max(0,w.cents-LEVELS[2])};
  }
  function compute(db={},options={}){
    const today=F.validDay(options.today)?options.today:F.torontoDay(Date.now());
    return replay(F.facts(db,options.report),db.achievements||{},today);
  }
  function replay(fact,legacy,today){
    const events=sortedRows(fact.events||[]).filter(r=>r.day<=today),shifts=sortedRows(fact.shifts||[]).filter(r=>r.day<=today),q=fact.quality||{};
    const dayFacts=new Map(),wk=new Map();let missingTips=0,missTime=0,missHr=0,missKm=0,unknownShift=0;
    const daily=d=>mapGet(dayFacts,d,()=>({day:d,rows:[],shifts:[],orders:0,cents:0}));
    for(const e of events){const d=daily(e.day);d.rows.push(e);d.orders+=n(e.orders);d.cents+=n(e.incomeCents);if(e.tipKnown===false&&e.orders>0)missingTips++}
    for(const s of shifts){daily(s.day).shifts.push(s);if(s.startMinute==null)missTime++;if(s.eligibleMinutes==null||s.completeIncome===false)missHr++;if(s.km100==null)missKm++;if(s.shiftLinked===false||s.completeIncome===false)unknownShift++;}
    const dayKeys=[...dayFacts.keys()].sort();
    for(const day of dayKeys){
      const d=dayFacts.get(day),start=F.monday(day),w=mapGet(wk,start,()=>({start,cents:0,dayKeys:[],activeDays:0,attained:null,firstHits:[null,null,null]}));
      w.cents+=d.cents;w.dayKeys.push(day);
      if(d.orders>0){w.activeDays++;if(w.activeDays===3)w.attained=day;}
      LEVELS.forEach((t,i)=>{if(w.cents>=t&&!w.firstHits[i])w.firstHits[i]=day;});
    }
    const hist=Object.create(null),earned=Object.create(null),defs=C.badges,byMetric=new Map();
    for(const def of defs)mapGet(byMetric,def.metric,()=>[]).push(def);
    const qualify=(def,val)=>def.strict?val>def.target:val>=def.target;
    function advance(metric,value,day,proof){
      if(!Number.isFinite(value))return;
      if(!hist[metric]||value>hist[metric].value)hist[metric]={value,evidence:proof,day};
      for(const b of byMetric.get(metric)||[])if(!earned[b.id]&&qualify(b,value))
        earned[b.id]={earnedDate:day,calcVersion:VERSION,evidence:proof.map(p=>({...p}))};
    }
    const archiveDates=Object.create(null),pb={},savePB=(key,value,day,proof)=>{
      if(!Number.isFinite(value))return;
      if(!pb[key]||value>pb[key].value)pb[key]={value,dates:[day],evidence:[proof]};
      else if(value===pb[key].value&&!pb[key].dates.includes(day)){pb[key].dates.push(day);pb[key].evidence.push(proof);}
    };
    const counts={orders:0,incomeCents:0,tipCents:0,km100:0,night:0,morning:0,weekend:0,mixedShift:0,eligibleShifts:0,knownStart:0,verifiedTips:0,tripTips:0,tripTipsAbove15:0,
      eligibleAt22:0,eligibleAt25:0,eligibleAt28:0,rain:0,cold:0,snow:0,knownKmShifts:0};
    let dailyRun=0,lastAttend='',dailyStart='',kmLast='',bestRatio=null;
    const platforms=new Map(),kmScopes=new Set();
    const samePlatform=(key,p)=>key==='uber'?/^(ue|uber|ubereats)$/i.test(p):/^(dd|doordash)$/i.test(p);
    const activePlatform=(o,key)=>Object.entries(o||{}).some(([p,v])=>samePlatform(key,p)&&v>0);
    for(const day of dayKeys){
      const d=dayFacts.get(day);
      for(const e of d.rows){
        counts.orders+=n(e.orders);counts.incomeCents+=n(e.incomeCents);counts.tipCents+=n(e.tipCents);
        if(e.platform)platforms.set(e.platform,(platforms.get(e.platform)||0)+n(e.orders));
      }
      const cproof=(label,val,unit)=>[evidence(day,label+'：'+(unit==='cents'?usd(val):val+' '+unit),d.rows[0]?.recordId)];
      advance('orders',counts.orders,day,cproof('截至該班日累計',counts.orders,'單'));
      advance('totalIncome',counts.incomeCents,day,cproof('截至該班日平台收入',counts.incomeCents,'cents'));
      advance('totalTip',counts.tipCents,day,cproof('截至該班日已知小費',counts.tipCents,'cents'));
      if(isWeekend(day)){counts.weekend+=d.orders;advance('weekend',counts.weekend,day,cproof('週末已完成配送累計',counts.weekend,'單'));}
      const rank=[...platforms].sort((a,b)=>b[1]-a[1]||firstDay(a[0],b[0]));
      if(rank.length>=2)advance('platformPair',rank[1][1],day,[evidence(day,rank.slice(0,2).map(([p,v])=>p+' '+v+' 單').join('、'))]);
      if(d.orders>0){
        if(dailyRun&&F.shiftDay(lastAttend,1)===day)dailyRun++;else {dailyRun=1;dailyStart=day;}
        lastAttend=day;
        advance('dayStreak',dailyRun,day,[evidence(dailyStart,'連續配送首日'),evidence(day,'連續配送達 '+dailyRun+' 日')]);
      }
      for(const s of d.shifts){
        const sProof=(msg)=>[evidence(day,msg,s.id)];
        if(s.completeIncome!==false&&s.shiftLinked!==false){
          savePB('shiftIncome',n(s.incomeCents),day,sProof('實際班次平台收入')[0]);
          savePB('shiftOrders',n(s.orders),day,sProof('實際班次完成配送')[0]);
          advance('shiftIncome',s.incomeCents,day,sProof('此班平台收入 '+usd(n(s.incomeCents))));
          advance('shiftOrders',s.orders,day,sProof('此班共 '+n(s.orders)+' 單'));
        }
        for(const x of s.customerTips||[]){
          if(!Number.isSafeInteger(x.cents)||x.cents<0)continue;
          counts.verifiedTips++;const p=evidence(day,'經核實單一送達小費 '+usd(x.cents),x.id||s.id);
          advance('customerTip',x.cents,day,[p]);savePB('customerTip',x.cents,day,p);
        }
        for(const x of s.tripTips||[]){
          if(!Number.isSafeInteger(x.cents)||x.cents<0)continue;
          counts.tripTips++;if(x.cents>1500)counts.tripTipsAbove15++;
          savePB('tripTip',x.cents,day,evidence(day,'整趟已知小費（可能疊單）',x.id||s.id));
        }
        if(Number.isSafeInteger(s.km100)&&s.km100>=0){
          counts.knownKmShifts++;counts.km100+=s.km100;kmScopes.add(s.kmScope||'已知里程');
          if(s.km100>0)kmLast=day;
          advance('km',counts.km100,day,sProof('累計已知里程 '+(counts.km100/100).toFixed(2)+' km'));
        }
        if(Number.isFinite(s.eligibleMinutes)&&s.eligibleMinutes>=240&&s.completeIncome!==false&&s.shiftLinked!==false){
          const min=s.eligibleMinutes,cents=n(s.incomeCents),num=cents*60,rate=Math.floor(num/min);
          counts.eligibleShifts++;
          for(const t of [22,25,28])if(num>=100*t*min)counts['eligibleAt'+t]++;
          const p=sProof('平台收入 '+usd(cents)+' ÷ 扣餐後上線 '+min+' 分鐘；包括等單');
          advance('hour',rate,day,p);
          for(const prior of C.legacyArchive||[])if(num>=prior.target*min&&!archiveDates[prior.id])archiveDates[prior.id]={day,proof:p};
          if(bestRatio===null||num*bestRatio.min>bestRatio.num*min){
            bestRatio={num,min};pb.hour={value:Math.round(num/min),dates:[day],evidence:p};
          }else if(num*bestRatio.min===bestRatio.num*min&&!pb.hour.dates.includes(day)){pb.hour.dates.push(day);pb.hour.evidence.push(p[0]);}
        }
        if(Number.isFinite(s.startMinute)&&s.startMinute>=0&&s.startMinute<1440&&s.shiftLinked!==false){
          counts.knownStart++;
          const m=s.startMinute, hour=Math.floor(m/60).toString().padStart(2,'0'),minute=(m%60).toString().padStart(2,'0');
          for(const [metric,condition] of [['night',m>=1320||m<300],['morning',m>=300&&m<420]])if(condition){
            counts[metric]++;advance(metric,counts[metric],day,sProof('首次開工 '+hour+':'+minute+'（多倫多），累計 '+counts[metric]+' 班'));
          }
        }
        if(s.shiftLinked!==false&&activePlatform(s.platformOrders,'uber')&&activePlatform(s.platformOrders,'dd')){
          counts.mixedShift++;advance('mixedShift',counts.mixedShift,day,sProof('本班 Uber 及 DoorDash 均有配送，累計 '+counts.mixedShift+' 班'));
        }
        if(s.shiftLinked!==false)for(const weather of new Set(s.weather||[])){
          if(!['rain','cold','snow'].includes(weather))continue;
          counts[weather]++;advance(weather,counts[weather],day,sProof('本班天氣：'+({rain:'雨',cold:'寒冷',snow:'下雪'})[weather]+'；累計 '+counts[weather]+' 班'));
        }
      }
    }
    const counters=Array.from({length:4},()=>({count:0,run:0,longest:0,start:null,last:null,firstDay:null,range:[],ranges:[]}));
    const weeks=[];let previousMax=0;
    const allStarts=[...wk.keys()].sort(),current=F.monday(today);
    for(const start of allStarts){
      const w=wk.get(start),end=F.shiftDay(start,6),week=weekMetadata(w,previousMax);weeks.push(week);
      previousMax=Math.max(previousMax,w.cents);
      const dayForWeek=w.dayKeys.at(-1),period=start+' 至 '+end;
      savePB('weekIncome',w.cents,start,evidence(dayForWeek,period+' · '+usd(w.cents)));
      // Replay crossings, not the arbitrary last day of a week, and only for a tier the final net week retained.
      let subtotal=0;
      for(const d of w.dayKeys){
        subtotal+=dayFacts.get(d).cents;
        advance('weekIncome',Math.min(w.cents,subtotal),d,[evidence(d,period+'；截至該日 '+usd(subtotal))]);
      }
      for(let i=0;i<4;i++){
        const c=counters[i],hit=i<3?(w.cents>=LEVELS[i]&&w.firstHits[i]):w.attained;
        if(!hit)continue;
        c.count++;
        const continued=c.last&&F.shiftDay(c.last,7)===start;
        c.run=continued?c.run+1:1;
        if(!continued)c.start=start;
        c.last=start;
        if(!c.firstDay)c.firstDay=hit;
        if(c.run>=c.longest){
          const range=[c.start,end];
          if(c.run>c.longest){c.longest=c.run;c.range=range;c.ranges=[];}
          c.ranges.push(range);
        }
        const label=i===3?'每週至少三個配送班日':'週收入達 '+usd(LEVELS[i]);
        const proofs=[evidence(c.start,'連續起點 · '+label),evidence(hit,'第 '+c.run+' 週達標（'+period+'）')];
        if(i<3){
          const rate=LEVELS[i]/100;
          advance('streak'+rate,c.run,hit,proofs);
          advance('weeks'+rate,c.count,hit,[evidence(c.firstDay,'首次達標'),evidence(hit,'累計第 '+c.count+' 個達標週 · '+label)]);
        }else advance('attendanceWeeks',c.run,hit,proofs);
      }
    }
    // Blank or incomplete current week does not break yesterday's run. A missing whole completed week does.
    const currentRun=(i)=>{const c=counters[i];return c.last===current||c.last===F.shiftDay(current,-7)?c.run:0};
    const active=wk.get(current)||{start:current,dayKeys:[],activeDays:0,cents:0,firstHits:[null,null,null]};
    const previous=weeks.filter(w=>w.start<current).reduce((max,w)=>Math.max(max,w.cents),0);
    const week={...weekMetadata(active,previous),stillOpen:true,
      recordCents:pb.weekIncome?.value||0,recordDays:pb.weekIncome?.dates||[],nextCents:LEVELS.find(t=>t>active.cents)??null,
      rows:LEVELS.map((targetCents,i)=>({targetCents,count:counters[i].count,firstDay:counters[i].firstDay,streak:currentRun(i),longest:counters[i].longest,range:counters[i].range,ranges:counters[i].ranges}))};
    if(counters[0].longest)pb.weekStreak={value:counters[0].longest,dates:counters[0].ranges.map(r=>r[0]),evidence:counters[0].ranges.map(r=>evidence(r[0],r[0]+' 至 '+r[1]))};
    if(counts.knownKmShifts)pb.km={value:counts.km100,dates:kmLast?[kmLast]:[],evidence:kmLast?[evidence(kmLast,'最後一筆已知里程')]:[]};
    const unknownCustomer=!counts.verifiedTips||q.partialCustomerTips||q.unknownCustomerTips||q.missingCustomerTips;
    const uberKm=kmScopes.size===1&&/uber|^ue$/i.test([...kmScopes][0]||'');
    const missing={
      customerTip:unknownCustomer?'缺少逐單資料；已知逐趟總額不等於單一顧客小費。':'',
      hour:missHr||!shifts.length?'缺少可核實的扣餐後上線時間或班次收入。':'',
      km:!counts.knownKmShifts&&'未有可確認的獨立里程。',
      night:missTime&&!counts.knownStart?'缺少實際首次開工時間。':'',morning:missTime&&!counts.knownStart?'缺少實際首次開工時間。':'',
      shiftIncome:unknownShift&&!pb.shiftIncome?'未能將收入唯一歸入實際班次。':'',shiftOrders:unknownShift&&!pb.shiftOrders?'未能將單數唯一歸入實際班次。':''
    };
    const currentVals={totalIncome:counts.incomeCents,totalTip:counts.tipCents,orders:counts.orders,km:counts.km100,
      weekIncome:active.cents,attendanceWeeks:currentRun(3),streak800:currentRun(0),streak1000:currentRun(1),
      dayStreak:lastAttend===today||lastAttend===F.shiftDay(today,-1)?dailyRun:0};
    const badges=defs.map(def=>{
      const award=earned[def.id],h=hist[def.metric];const why=missing[def.metric]||'';
      const historical=h?.value??(why?null:0);
      const live=Object.hasOwn(currentVals,def.metric)&&(!why||h)?currentVals[def.metric]:historical;
      // The award and its first proof are historical; a broken streak is not 'one week away'.
      return {...def,value:award?historical:live,currentValue:live,bestValue:historical,earnedDate:award?.earnedDate||null,
        evidence:award?.evidence||h?.evidence||[],status:award?'unlocked':why?'pending':'locked',pendingReason:!award?why:''};
    });
    const titles={shiftIncome:'最高單班收入',weekIncome:'最高單週收入',shiftOrders:'單班最多配送',hour:'最高合資格時薪',
      customerTip:'最高已驗證顧客小費',weekStreak:'最長每週達標紀錄',km:'累計已知里程',tripTip:'最高單趟小費'};
    const notes={shiftIncome:'單一實際班次 · 平台收入',weekIncome:'星期一至星期日',shiftOrders:'配送單數，非趟數',hour:'扣餐後至少 4 小時 · 保留等單',customerTip:'單一顧客 · 不含疊單總額',
      weekStreak:'每週至少 $800',km:uberKm?'已知里程／Uber；不代表全平台總里程。':'只計可確認的獨立里程。',tripTip:'整趟合計，可能包含多個顧客'};
    const pbVal=(k,v)=>k==='shiftOrders'?v+' 單':k==='weekStreak'?v+' 週':k==='km'?(v/100).toLocaleString('en-CA',{maximumFractionDigits:2})+' km':k==='hour'?usd(v)+'/h':usd(v);
    const pbs=Object.keys(titles).map(k=>{const r=pb[k];return {key:k,label:titles[k],value:r?.value??null,display:r?pbVal(k,r.value):'未有紀錄',dates:r?.dates||[],evidence:r?.evidence||[],pending:!r,note:notes[k]};});
    const records=Object.fromEntries(Object.entries(pb).sort(([a],[b])=>firstDay(a,b)).map(([k,r])=>[k,r.value]));
    // Archive stamps stay verbatim in the original namespace. They're never proof of a verified threshold.
    const archive=(C.legacyArchive||[]).filter(a=>legacy&&Object.hasOwn(legacy,a.id)).map(a=>({
      ...a,stamp:legacy[a.id],status:archiveDates[a.id]?'corroborated':counts.eligibleShifts?'archived':'pending',
      earnedDate:archiveDates[a.id]?.day||null,evidence:archiveDates[a.id]?.proof||[],
      description:(a.description||'舊版上線時薪勳章。')+(counts.eligibleShifts&&!archiveDates[a.id]?' 現有合資格班次未達這個舊門檻。':'')
    }));
    return {version:VERSION,calculatedDay:today,badges,pbs,week,weeks:weeks.reverse(),legacy:archive,newIds:[],quality:q,
      counts:{...counts,platforms:Object.fromEntries(platforms)},attendance:{current:currentRun(3),longest:counters[3].longest,currentDays:dailyRun&&(lastAttend===today||lastAttend===F.shiftDay(today,-1))?dailyRun:0},
      evidenceInfo:{coverage:notes.km,unmatched:q.unassignedDeliveries||q.unmatched||0},ledger:{version:VERSION,earned,records}};
  }
  return Object.freeze({compute,replay,VERSION});
});
