/* RUNLOG achievement definitions. A target is expressed in its smallest unit:
   cents (CAD), cents per hour, hundredths of a kilometre, or a whole count.
   Keep public IDs stable; changing evidence rules does not migrate old timestamps. */
(function (root, build) {
  const catalogue = build();
  if (typeof module === 'object' && module.exports) module.exports = catalogue;
  else root.DKCatalog = catalogue;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  const badges = [];
  const B = '青銅', S = '白銀', G = '黃金', D = '鑽石';
  const fmt = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  const money = n => '$' + fmt(n);
  function series(metric, category, unit, icon, describe, rows, strict = false) {
    const scale = ['cents', 'hourCents', 'km100'].includes(unit) ? 100 : 1;
    for (const [id, amount, name, tier] of rows) {
      badges.push(Object.freeze({id, metric, category, icon, name, description: describe(amount),
        tier, target: amount * scale, unit, ...(strict ? {strict:true} : {})}));
    }
  }
  series('dayStreak', '連續出勤', '日', '🔥', n => '連續 ' + n + ' 個班日各完成至少 1 單。', [
    ['streak3', 3, '三日開張', B], ['streak7', 7, '七日不斷線', S],
    ['streak14', 14, '雙週長跑', G], ['streak30', 30, '三十日接力', D]
  ]);
  series('attendanceWeeks', '連續出勤', '週', '🗓️', n => '連續 ' + n + ' 週，每週至少有 3 個班日完成配送。', [
    ['attWeeks4', 4, '連跑四週', S], ['attWeeks8', 8, '八週有約', G],
    ['attWeeks12', 12, '一季不缺席', G], ['attWeeks26', 26, '半年老拍檔', D]
  ]);
  series('orders', '累計配送', '單', '📦', n => '所有平台合計完成 ' + fmt(n) + ' 單配送。', [
    ['ord1', 1, '第一單到步', B], ['ord10', 10, '十單開路', B],
    ['ord50', 50, '五十次敲門', S], ['ord100', 100, '百單熟路', G],
    ['ord500', 500, '五百份送達', D], ['ord1000', 1000, '千單騎士', D],
    ['ord2000', 2000, '雙千里程碑', D], ['ord3000', 3000, '三千次交收', D],
    ['ord5000', 5000, '五千單常客', D], ['ord10000', 10000, '萬單街坊', D]
  ]);
  series('shiftOrders', '單班配送', '單', '🛵', n => '在同一個實際班次內完成 ' + n + ' 單配送。', [
    ['shiftOrd30', 30, '三十單滿載', B], ['shiftOrd35', 35, '穿街過巷', S],
    ['shiftOrd40', 40, '四十單快線', G], ['shiftOrd45', 45, '一班走四方', G],
    ['shiftOrd50', 50, '五十單專列', D]
  ]);
  series('shiftIncome', '單班收入', 'cents', '💵', n => '同一個實際班次的已記錄平台收入達 ' + money(n) + '。', [
    ['day100', 100, '一班破百', B], ['day200', 200, '兩百俱樂部', S],
    ['day250', 250, '一班兩百半', G], ['day300', 300, '三百封袋', G],
    ['day500', 500, '五百大班', D]
  ]);
  series('totalIncome', '累計收入', 'cents', '💰', n => '按所屬班日累計平台收入達 ' + money(n) + '。', [
    ['tot1k', 1000, '第一個千元', S], ['tot5k', 5000, '五千起步', G],
    ['tot10k', 10000, '萬元俱樂部', D], ['tot15k', 15000, '萬五進站', D],
    ['tot25k', 25000, '兩萬五長征', D], ['tot50k', 50000, '五萬大關', D],
    ['tot100k', 100000, '十萬里程碑', D]
  ]);
  // Fixed programme thresholds, deliberately independent of the profile's personal goal.
  series('weekIncome', '每週挑戰', 'cents', '🏅', n => '同一週（週一至週日）的平台收入達 ' + money(n) + '。', [
    ['week800', 800, '白銀收入週', S], ['week1000', 1000, '黃金收入週', G],
    ['week1200', 1200, '鑽石收入週', D]
  ]);
  series('streak800', '每週挑戰', '週', '🔗', n => '連續 ' + n + ' 週，每週平台收入至少 $800。', [
    ['chain800x3', 3, '銀線三連', S], ['chain800x5', 5, '銀線五連', G],
    ['chain800x10', 10, '銀線十連', G], ['chain800x12', 12, '十二週銀河', D]
  ]);
  series('streak1000', '每週挑戰', '週', '⛓️', n => '連續 ' + n + ' 週，每週平台收入至少 $1,000。', [
    ['chain1000x2', 2, '千元雙響', G], ['chain1000x4', 4, '千元四重奏', D]
  ]);
  series('weeks800', '每週挑戰', '週', '🎟️', n => '累計 ' + n + ' 個不同星期，平台收入各達 $800。', [
    ['count800x5', 5, '第五枚銀章', S], ['count800x10', 10, '十枚銀章', G],
    ['count800x25', 25, '銀章收藏家', G], ['count800x50', 50, '五十枚銀章', D]
  ]);
  series('weeks1000', '每週挑戰', '週', '🏆', n => '累計 ' + n + ' 個不同星期，平台收入各達 $1,000。', [
    ['count1000x5', 5, '第五枚金章', G], ['count1000x10', 10, '十枚金章', G],
    ['count1000x25', 25, '金章收藏家', D]
  ]);
  series('weeks1200', '每週挑戰', '週', '💎', n => '累計 ' + n + ' 個不同星期，平台收入各達 $1,200。', [
    ['count1200x2', 2, '雙鑽入袋', D], ['count1200x5', 5, '五鑽成列', D],
    ['count1200x10', 10, '十鑽收藏家', D]
  ]);
  series('totalTip', '小費', 'cents', '🪙', n => '配送紀錄中已知的平台小費合計達 ' + money(n) + '。', [
    ['tip100', 100, '百元心意', B], ['tip500', 500, '五百元謝意', S],
    ['tip1k', 1000, '千元心意', G], ['tip2k', 2000, '雙千謝意', G],
    ['tip5k', 5000, '五千元心意', D]
  ]);
  series('customerTip', '小費', 'cents', '💌', n => '一位顧客的已驗證小費超過 ' + money(n) + '（不計全班或疊單總額）。', [
    ['tipBig', 15, '一份驚喜', S], ['tipGod', 30, '特大心意', G]
  ], true);
  series('km', '里程', 'km100', '🛞', n => '不重複累計的已知里程達 ' + fmt(n) + ' km。', [
    ['km100', 100, '百公里開路', B], ['km500', 500, '熟門熟路', S],
    ['km1000', 1000, '千公里騎士', G], ['km3000', 3000, '三千公里路書', G],
    ['km5000', 5000, '五千公里遠征', D], ['km10000', 10000, '萬公里車轍', D]
  ]);
  series('hour', '時薪', 'hourCents', '⏱️', n => '扣餐後上線滿 4 小時，同班平台時薪達 ' + money(n) + '（計等單）。', [
    ['hr22', 22, '穩陣配速', B], ['hr25', 25, '效率騎士', S],
    ['hr28', 28, '快線配速', G], ['hr30', 30, '三十元節拍', D]
  ]);
  series('night', '時段', '班', '🌙', n => '累計 ' + n + ' 班實際首次開工在 22:00–翌日 04:59。', [
    ['night10', 10, '夜行者', S], ['night25', 25, '夜路熟客', S],
    ['night50', 50, '暗夜騎士', G], ['night100', 100, '百夜同行', D]
  ]);
  series('morning', '時段', '班', '🌅', n => '累計 ' + n + ' 班實際首次開工在 05:00–06:59。', [
    ['morn5', 5, '黎明報到', S], ['morn20', 20, '晨光常客', G], ['morn50', 50, '追光騎士', D]
  ]);
  series('weekend', '時段', '單', '☕', n => '所屬班日為星期六或日的配送累計達 ' + fmt(n) + ' 單。', [
    ['wknd50', 50, '週末戰士', G], ['wknd200', 200, '週末快線', G],
    ['wknd500', 500, '週末常駐', D], ['wknd1000', 1000, '週末千單王', D]
  ]);
  series('platformPair', '平台', '單', '🎯', n => '任意兩個不同平台各自累計完成至少 ' + n + ' 單。', [
    ['allPlat', 10, '雙線起步', G], ['master', 50, '雙線老手', D], ['pair100', 100, '雙線百單', D]
  ]);
  series('mixedShift', '平台', '班', '🤝', n => '有 ' + n + ' 個實際班次，同一班內 Uber 與 DoorDash 各完成至少 1 單。', [
    ['mixed1', 1, '雙平台同班', B], ['mixed10', 10, '雙平台拍檔', S], ['mixed25', 25, '雙平台換線王', G],
    ['mixed50', 50, '雙平台長跑', G], ['mixed100', 100, '百班雙響', D]
  ]);
  series('rain', '天氣', '班', '🌧️', n => '有雨記錄的實際班次累計 ' + n + ' 班；每班只計一次。', [['rain', 5, '雨中騎士', S]]);
  series('cold', '天氣', '班', '🧣', n => '有寒冷記錄的實際班次累計 ' + n + ' 班；每班只計一次。', [['cold', 5, '寒冬戰士', G]]);
  series('snow', '天氣', '班', '❄️', n => '有下雪記錄的實際班次累計 ' + n + ' 班；每班只計一次。', [['snow', 5, '雪地車轍', G]]);
  // Archive-only descriptors never enter the verified denominator or unlock notifications.
  const legacyArchive = [ ['hr35', '速度之王', 3500, G], ['hr50', '時薪神話', 5000, D] ]
    .map(([id, name, target, tier]) => Object.freeze({id, name, target, tier, icon:'⏱️',
      unit:'hourCents', description:'舊版以未核實扣餐的上線時間計算，原有時間戳只作歷史參考。'}));
  return Object.freeze({badges:Object.freeze(badges), legacyArchive:Object.freeze(legacyArchive)});
});
