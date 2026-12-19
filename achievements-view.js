/* RUNLOG achievement dashboard. Only this view touches the DOM; every imported string is text. */
(function (global) {
  'use strict';
  const memory = new WeakMap();
  const numeric = v => typeof v === 'number' && Number.isFinite(v);
  const integer = new Intl.NumberFormat('en-CA', {maximumFractionDigits:2});
  const monetary = new Intl.NumberFormat('en-CA', {style:'currency',currency:'CAD',minimumFractionDigits:2});
  const money = cents => numeric(cents) ? monetary.format(cents / 100) : '未有紀錄';
  const dollars = cents => '$' + integer.format(cents / 100);
  const percent = (n,t) => numeric(n) && numeric(t) && t > 0 ? Math.max(0, Math.min(100, 100*n/t)) : 0;
  const ymd = v => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v);
  const dateText = v => ymd(v) ? v.replaceAll('-', '/') : String(v ?? '');
  const endOfWeek = v => { if (!ymd(v)) return ''; const d=new Date(v+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+6);return d.toISOString().slice(0,10); };
  const rangeText = (a,b) => [a,b].filter(Boolean).map(v=>dateText(v)).join(' – ');
  const weeklyTier = ['未達級','白銀','黃金','鑽石'];
  const thresholds = [80000,100000,120000];
  const filters = [['all','全部'],['unlocked','已解鎖'],['locked','未解鎖'],['pending','待驗證']];
  const statusText = s => ({unlocked:'已驗證',locked:'未解鎖',pending:'待驗證'}[s] || '待驗證');
  const freshThreshold = b => numeric(b.target) ? b.target + (b.strict ? 1 : 0) : null;
  const list = v => Array.isArray(v) ? v : [];
  const objText = v => typeof v === 'string' || typeof v === 'number' ? String(v) : '';
  const split = () => el('span','av-sep','·');
  function el(tag,cl,txt) { const n=document.createElement(tag); if(cl)n.className=cl;if(txt!==undefined)n.textContent=String(txt);return n; }
  function button(text,cl,title) {const b=el('button',cl,text);b.type='button';if(title)b.setAttribute('aria-label',title);return b;}
  function section(title,en) {const a=el('section','card av-section'), h=el('h3','av-heading',title);h.append(el('span','en',en));a.append(h);return a;}
  function marker() {const m=el('i','av-chevron');m.setAttribute('aria-hidden','true');return m;}
  function bar(value,max,label,variant='') {
    const out=el('span','av-bar '+variant), fill=el('i');out.setAttribute('role','progressbar');
    out.setAttribute('aria-label',label);out.setAttribute('aria-valuemin','0');out.setAttribute('aria-valuemax','100');
    const p=percent(value,max);out.setAttribute('aria-valuenow',String(Math.floor(p)));fill.style.width=p+'%';out.append(fill);return out;
  }
  function fmt(v,unit) {
    if(!numeric(v))return '未有紀錄';
    if(unit==='cents')return money(v); if(unit==='hourCents')return money(v)+'/h';
    if(unit==='km100')return integer.format(v/100)+' km';
    return integer.format(v)+(unit ? ' '+unit : '');
  }
  function progressText(b) {
    if (!numeric(b.value)) return b.pendingReason || '未有可核實紀錄';
    return fmt(b.value,b.unit)+' / '+(b.strict?'超過 ':'')+fmt(b.target,b.unit);
  }
  function gap(b) {
    const t=freshThreshold(b); if(!numeric(b.value)||!numeric(t)) return b.pendingReason || '未有可核實紀錄';
    if(b.status==='pending')return b.pendingReason||'尚欠達標證據';
    return b.status==='unlocked'?'已達標':'尚差 '+fmt(Math.max(0,t-b.value),b.unit);
  }
  function remember(state,set,key,d,initial=false) {
    if(state[set].has(key) || initial)d.open=true;
    d.addEventListener('toggle',()=>{if(d.open)state[set].add(key);else state[set].delete(key);});
  }
  function evidence(b) {
    const wrap=el('div','av-badge-detail'), hints=el('div','av-caption');
    if(b.status==='unlocked' && b.earnedDate) hints.textContent='首次達標：'+dateText(b.earnedDate);
    else if(b.status==='pending')hints.textContent=b.pendingReason||'尚欠可驗證紀錄。';
    else hints.textContent=gap(b);
    wrap.append(hints);
    const entries=list(b.evidence); if(!entries.length){wrap.append(el('div','av-foot',b.status==='unlocked'?'未另外提供來源明細。':'未有達標證據。'));return wrap;}
    wrap.append(el('div','av-evidence-title',b.status==='unlocked'?'達標證據與相關班日':'已有證據與相關班日'));
    const points=el('ul','av-evidence');points.dataset.avEvidenceList='';
    let seen=0;const more=button('顯示更多證據','fchip av-more');
    function appendPage(){
      const end=Math.min(seen+12,entries.length);
      for(;seen<end;seen++){
        const e=entries[seen], li=el('li');
        if(typeof e==='string'){ li.textContent=dateText(e); }
        else if(e && typeof e==='object') {
          const label=objText(e.label), stamp=dateText(e.day||e.date||e.start||''), id=objText(e.id);
          if(stamp)li.append(el('span','av-date',stamp));
          if(label)li.append(el('span','av-proof-label',label));
          if(id)li.append(el('code','av-proof-id',id));
          if(!li.childNodes.length)li.append(el('span','','相關班次紀錄'));
        }
        points.append(li);
      }
      if(seen>=entries.length)more.remove();else more.textContent='更多證據（尚有 '+(entries.length-seen)+' 筆）';
    }
    wrap.append(points,more);more.addEventListener('click',appendPage);appendPage();return wrap;
  }
  function badge(b,state,isNext=false) {
    const d=el('details','av-badge av-'+(b.status||'pending')+(isNext?' av-next-badge':''));
    d.dataset.avBadge=String(b.id);if(state.fresh.has(b.id)&&b.status==='unlocked')d.classList.add('av-new');
    const head=el('summary','av-badge-head'), icon=el('span','av-icon',b.icon||'🏅'), content=el('span','av-badge-copy');
    icon.setAttribute('aria-hidden','true');const first=el('span','av-badge-top'), name=el('strong','av-badge-name',b.name);
    const tier=el('span','av-tier',b.tier||''); tier.dataset.tier=b.tier||'';first.append(name,tier);
    content.append(first,el('span','av-desc',b.description||''));
    const foot=el('span','av-badge-foot'), value=el('span','av-number',progressText(b));
    if(!numeric(b.value))value.className='av-foot';foot.append(value);
    if(!isNext && b.status==='unlocked')foot.append(el('span','av-done','✓ '+dateText(b.earnedDate||'')));
    else foot.append(el('span',b.status==='pending'?'av-pending':'av-gap',b.status==='pending'?(b.pendingReason?.includes('缺少逐單資料')?'缺少逐單資料':statusText(b.status)):gap(b)));
    content.append(foot);
    if(isNext) content.append(bar(b.value,freshThreshold(b),'即將解鎖：'+b.name));
    head.append(icon,content,marker());d.append(head);
    const key=(isNext?'next:':'badge:')+b.id;
    function show(){if(d.open&&!d.querySelector('.av-badge-detail'))d.append(evidence(b));}
    remember(state,'openBadges',key,d);d.addEventListener('toggle',show);show();return d;
  }
  function personalBests(model,state) {
    const block=section('個人最佳紀錄','PERSONAL BEST'), grid=el('div','av-pbs');
    for(const p of list(model.pbs)){
      const key=p.key||p.label, box=el('details','av-pb'), h=el('summary','av-pb-summary'), vals=list(p.dates);
      box.dataset.avPb=String(key);const freshPB=list(model.newRecords).includes(key);if(freshPB)box.classList.add('av-personal-record');const title=el('span','av-pb-label',p.key==='km' && String(p.note||'').includes('已知里程／Uber')?'已知里程／Uber':p.label);
      const value=el('strong','av-pb-value',p.display||'未有紀錄');if(p.pending||!p.display)value.classList.add('av-unset');
      const tail=el('span','av-pb-tail'), first=el('span','av-pb-when',vals.length ? dateText(vals[0]) : (p.pending?'待補證據':'未有日期'));
      tail.append(first);if(freshPB)tail.append(el('span','av-week-record','新紀錄'));if(vals.length>1)tail.append(el('span','av-more-count','+'+(vals.length-1)));tail.append(marker());
      h.append(title,value,tail);box.append(h);
      const summary=el('div','av-pb-detail');if(p.note)summary.append(el('p','av-foot',p.note));
      if(vals.length){summary.append(el('span','av-evidence-title','紀錄日期'));const ds=el('ul','av-when-list');for(const dt of vals)ds.append(el('li','av-date',dateText(dt)));summary.append(ds);}
      const rows=list(p.evidence);
      if(rows.length){
        const proof=el('ul','av-evidence');
        rows.forEach(e=>{if(!e||typeof e!=='object')return;const entry=el('li','',objText(e.label));
          if(e.id)entry.append(el('code','av-proof-id',objText(e.id)));proof.append(entry);});summary.append(proof);
      }
      if(!summary.childNodes.length)summary.append(el('p','av-foot','有可驗證的紀錄後，會在這裡列出相關班日。'));
      box.append(summary);remember(state,'openPbs',key,box);grid.append(box);
    }
    if(!grid.childNodes.length)grid.append(el('p','av-empty','完成第一班後，個人最佳會在這裡出現。'));
    block.append(grid);return block;
  }
  function nextUp(model,state) {
    const block=section('即將解鎖','NEXT UP'), stack=el('div','av-next-list');stack.dataset.avNext='';
    const choices=list(model.badges).filter(b=>b.status==='locked'&&numeric(b.value)&&numeric(b.target)&&b.target>0);
    choices.sort((a,b)=>percent(b.value,freshThreshold(b))-percent(a.value,freshThreshold(a)) || ((a.value>0)===(b.value>0)?0:a.value>0?-1:1) || (a.rank??0)-(b.rank??0));
    for(const b of choices.slice(0,4))stack.append(badge(b,state,true));
    if(!stack.childNodes.length)stack.append(el('p','av-empty',list(model.badges).every(b=>b.status==='unlocked')?'所有可見勳章均已解鎖。':'未有可以估算差距的挑戰。補充紀錄後會自動更新。'));
    block.append(stack);return block;
  }
  function weekCard(model,state){
    const block=section('每週收入挑戰','WEEKLY CHALLENGE');block.dataset.avWeek='';
    const cur=model.week||{}, byStart=new Map();
    for(const w of list(model.weeks))if(ymd(w.start))byStart.set(w.start,{...w,end:w.end||endOfWeek(w.start)});
    if(ymd(cur.start))byStart.set(cur.start,{...byStart.get(cur.start),...cur,end:cur.end||endOfWeek(cur.start)});
    const weeks=[...byStart.values()].sort((a,b)=>a.start.localeCompare(b.start));
    if(!weeks.length){block.append(el('p','av-empty','未有星期紀錄。'));return block;}
    if(!byStart.has(state.week))state.week=cur.start||weeks.at(-1).start;
    const controls=el('div','av-week-controls'), prev=button('‹','av-nav-button','上一個有紀錄的星期'), next=button('›','av-nav-button','下一個有紀錄的星期');
    const label=el('span','av-week-date'), current=button('本週','fchip av-week-today','返回本週'), track=el('div','av-week-turn');track.append(prev,next);
    controls.append(label,current,track);const content=el('div','av-week-body');content.setAttribute('aria-live','polite');block.append(controls,content);
    function draw(){
      const ix=weeks.findIndex(w=>w.start===state.week), w=weeks[ix], isCurrent=w.start===cur.start;
      prev.disabled=ix===0;next.disabled=ix===weeks.length-1;current.hidden=isCurrent||!ymd(cur.start);
      label.textContent=rangeText(w.start,w.end);content.replaceChildren();
      const amount=numeric(w.cents)?w.cents:null, tier=amount===null?0:thresholds.filter(t=>amount>=t).length, peak=Math.max(0,...weeks.filter(q=>numeric(q.cents)).map(q=>q.cents));
      const heading=el('div','av-week-value'), v=el('strong','av-week-money',money(amount));heading.append(v);
      const chip=el('span','av-tier',tier?weeklyTier[tier]:(isCurrent?'進行中':'未達級'));chip.dataset.tier=weeklyTier[tier];heading.append(chip);
      const before=weeks.slice(0,ix).filter(w=>numeric(w.cents)&&w.cents>0), prior=before.length?Math.max(...before.map(w=>w.cents)):null;
      if(amount>0 && prior!==null && amount>prior)heading.append(el('span','av-week-record','↑ 刷新紀錄'));
      else if(amount>0 && prior!==null && amount===prior)heading.append(el('span','av-week-record','＝ 追平當時紀錄'));
      else if(tier===3)heading.append(el('span','av-foot',prior===null?'首個週紀錄':'未刷新紀錄'));
      content.append(heading);
      const goalNote=amount===null?'未有已核實的週收入':tier<3?'距離'+weeklyTier[tier+1]+'尚差 '+money(thresholds[tier]-amount):'高於鑽石門檻 '+money(amount-thresholds[2]);
      content.append(el('p','av-week-message',goalNote));
      const bars=el('div','av-week-bars');thresholds.forEach((t,i)=>{
        const row=el('div','av-step'), rowLabel=el('span','av-step-title',weeklyTier[i+1]+' '+dollars(t));
        row.append(rowLabel,bar(amount,t,weeklyTier[i+1]+'固定週門檻 '+dollars(t),'av-t'+i),el('span','av-step-pct',amount===null?'—':Math.floor(percent(amount,t))+'%'));bars.append(row);
      });content.append(bars);
      const rec=el('p','av-week-recordline');rec.append(el('span','av-foot','歷史最高 '),el('strong','av-number',peak>0?money(peak):'未有紀錄'));
      const firstRow=list(cur.rows).find(r=>r.targetCents===thresholds[0]);if(firstRow){rec.append(split(),el('span','av-foot','白銀現連續 '),el('strong','av-number',(firstRow.streak??0)+' 週'));}content.append(rec);
      if(!tier&&isCurrent)content.append(el('p','av-foot','本週仍在進行，不會提早截斷連續紀錄。'));
    }
    prev.onclick=()=>{const i=weeks.findIndex(w=>w.start===state.week);if(i>0){state.week=weeks[i-1].start;draw();}};
    next.onclick=()=>{const i=weeks.findIndex(w=>w.start===state.week);if(i+1<weeks.length){state.week=weeks[i+1].start;draw();}};
    current.onclick=()=>{state.week=cur.start;draw();};
    const details=el('details','av-week-history');const sm=el('summary','av-minor-summary');sm.append(el('span','','各級歷史紀錄'),marker());details.append(sm);
    for(const r of list(cur.rows)){
      const i=thresholds.indexOf(r.targetCents);if(i<0)continue;
      const ll=el('div','av-week-level'), title=el('strong','',weeklyTier[i+1]+' '+dollars(r.targetCents));
      const spans=[['累計',r.count],['現連續',r.streak],['最長',r.longest]].map(([l,n])=>l+' '+(n??0)+' 週').join('　');
      ll.append(title,el('span','av-split-stat',spans));
      ll.append(el('span','av-foot','首次達標：'+(r.firstDay?dateText(r.firstDay):'未有紀錄')+(list(r.range).length?'　最長紀錄：'+rangeText(...r.range):'')));
      details.append(ll);
    }
    draw();block.append(details);remember(state,'misc','weekHistory',details);return block;
  }
  function catalogue(model,state) {
    const block=section('全部成就','BADGE BOOK'), toolbar=el('div','av-filters'), groups=el('div','av-groups'), notice=el('span','av-sr');
    toolbar.setAttribute('role','group');toolbar.setAttribute('aria-label','成就狀態');notice.setAttribute('role','status');
    block.append(toolbar,notice,groups); const all=list(model.badges);
    for(const [id,name] of filters){const b=button(name,'fchip');b.dataset.avFilter=id;b.onclick=()=>{state.filter=id;draw();};toolbar.append(b);}
    function draw(){
      const visible=all.filter(b=>state.filter==='all'||b.status===state.filter);
      for(const b of toolbar.children){const active=b.dataset.avFilter===state.filter;b.classList.toggle('on',active);b.setAttribute('aria-pressed',String(active));}
      groups.replaceChildren();notice.textContent='共 '+visible.length+' 個成就';
      const cats=new Map();for(const b of all){const c=b.category||'其他';if(!cats.has(c))cats.set(c,[]);cats.get(c).push(b);}
      for(const [c,bs] of cats){
        const matches=bs.filter(b=>state.filter==='all'||state.filter===b.status);if(!matches.length)continue;
        const d=el('details','av-cat');d.dataset.avCategory=c;const s=el('summary','av-cat-head'), caption=el('span','av-cat-title',c);
        const earned=bs.filter(b=>b.status==='unlocked').length, ct=el('span','av-cat-count',earned+' / '+bs.length);
        ct.setAttribute('aria-label',earned+' 個已驗證，合共 '+bs.length+' 個');s.append(caption,ct,marker());d.append(s);
        const key=state.filter+':'+c;
        function fill(){if(!d.open||d.querySelector('.av-badges'))return;const div=el('div','av-badges');for(const b of matches)div.append(badge(b,state));d.append(div);}
        remember(state,'openCats',key,d);d.addEventListener('toggle',fill);fill();groups.append(d);
      }
      if(!groups.childNodes.length)groups.append(el('p','av-empty',state.filter==='unlocked'?'暫時未有已驗證勳章。':state.filter==='pending'?'沒有待驗證的勳章。':'沒有符合此篩選的勳章。'));
    }
    draw();return block;
  }
  function archive(model,state) {
    const old=list(model.legacy);
    if(!old.length)return null;
    const d=el('details','card av-sources av-archive'), head=el('summary','av-minor-summary');
    head.append(el('span','','舊版挑戰存檔（'+old.length+' 項）'),marker());d.append(head);
    d.append(el('p','av-foot','舊版勳章獨立保存，不計入已驗證解鎖總數。'));
    for(const row of old) {
      const item=el('div','av-week-level');item.append(el('strong','',row.name),el('span','av-foot',row.description||''));
      const stamp=typeof row.stamp==='number'?new Date(row.stamp):null;
      const stamped=stamp&&Number.isFinite(stamp.getTime())?new Intl.DateTimeFormat('zh-Hant-CA',{timeZone:'America/Toronto',year:'numeric',month:'2-digit',day:'2-digit'}).format(stamp):objText(row.stamp);
      if(stamped)item.append(el('span','av-foot','舊版記錄日期：'+stamped));
      if(row.earnedDate)item.append(el('span','av-foot','新證據首次達標：'+dateText(row.earnedDate)));
      else if(row.status==='pending')item.append(el('span','av-foot','未有足夠扣餐後時薪證據'));
      d.append(item);
    }
    remember(state,'misc','archive',d);return d;
  }
  function sources(model,state,actions) {
    const d=el('details','card av-sources'),sum=el('summary','av-minor-summary');
    sum.append(el('span','','補充成就證據'),marker());d.append(sum);
    const info=model.evidenceInfo||{};
    d.append(el('p','av-foot','成就以多倫多時間及所屬班日重算。逐趟小費與班次對照只作證據，不會重複加入收入。'));
    if(info.coverage)d.append(el('p','av-foot',objText(info.coverage)));
    if(numeric(info.unmatched)&&info.unmatched>0)d.append(el('p','av-foot','有 '+info.unmatched+' 個班次未能配對。'));
    if(typeof actions.onEvidenceFile==='function'){
      const lab=el('label','av-file-label','載入 Claude v2 證據 JSON'), input=el('input','av-file');input.type='file';input.accept='.json,application/json';input.dataset.avEvidenceFile='';lab.append(input);
      input.addEventListener('change',()=>{const f=input.files?.[0];input.value='';if(f)actions.onEvidenceFile(f);});d.append(lab);
    }
    if(typeof actions.onExportBackup==='function'){const b=button('匯出目前備份','btn btn-ghost btn-sm');b.onclick=()=>actions.onExportBackup();d.append(b);}
    remember(state,'misc','sources',d);return d;
  }
  function total(root,container,model) {
    const all=list(model.badges), earned=all.reduce((n,b)=>n+(b.status==='unlocked'?1:0),0), pct=all.length?Math.round(100*earned/all.length):0;
    const view=root.closest('#view-achv'), count=view?.querySelector('#achvCount'), barElem=view?.querySelector('#achvBar'), pctElem=view?.querySelector('#achvPct');
    if(count&&barElem&&pctElem){count.textContent=earned+' / '+all.length;count.setAttribute('aria-label','已驗證 '+earned+' 枚，共 '+all.length+' 枚');
      pctElem.textContent=pct+'%';barElem.style.width=pct+'%';const track=barElem.parentElement;track.removeAttribute('aria-hidden');
      track.setAttribute('role','progressbar');track.setAttribute('aria-label','已驗證解鎖進度');track.setAttribute('aria-valuenow',String(earned));track.setAttribute('aria-valuemin','0');track.setAttribute('aria-valuemax',String(all.length||1));
      const title=count.closest('.card')?.querySelector('h3');
      if(title && !title.textContent.includes('已驗證') && !title.querySelector('.av-verified'))title.append(el('span','av-verified','已驗證解鎖'));return;}
    const r=section('已驗證解鎖','TOTAL PROGRESS');r.append(el('div','av-counter',earned+' / '+all.length+'　'+pct+'%'),bar(earned,all.length,'總進度'));container.append(r);
  }
  function render(root,model={},actions={}) {
    if(!root)return;
    let state=memory.get(root);
    if(!state){state={filter:'all',week:'',openCats:new Set(),openBadges:new Set(),openPbs:new Set(),misc:new Set(),fresh:new Set()};memory.set(root,state);}
    state.fresh=new Set(list(model.newIds));const box=el('div','dkav');
    total(root,box,model);box.append(personalBests(model,state),nextUp(model,state),weekCard(model,state),catalogue(model,state));
    const old=archive(model,state);if(old)box.append(old);box.append(sources(model,state,actions));
    root.replaceChildren(box);
  }
  global.DKView={render};
}(typeof window!=='undefined'?window:globalThis));
