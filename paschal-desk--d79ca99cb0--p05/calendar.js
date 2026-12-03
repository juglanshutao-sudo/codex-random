'use strict';
// Structured input and pure integer arithmetic. Both browser and CLI use this module.
const Paschal = (() => {
  const div = (a,b) => Math.floor(a/b);
  const mod = (a,b) => ((a%b)+b)%b;
  const weekdays = ['mon','tue','wed','thu','fri','sat','sun'];
  const dayNames = ['星期一','星期二','星期三','星期四','星期五','星期六','星期日'];
  const feasts = {
    easter:['复活节',0], palm:['棕枝主日',-7], goodfriday:['受难日',-2],
    rogation:['祈祷主日',35], ascension:['升天节',39], pentecost:['五旬节',49]
  };
  const profiles = {
    rome1582:['1582-10-04','1582-10-15'],
    britain1752:['1752-09-02','1752-09-14']
  };
  const calendars = ['julian','gregorian'];

  function integer(value, min, max, name) {
    const n = Number(value);
    if (!/^\d+$/.test(String(value)) || !Number.isSafeInteger(n) || n<min || n>max)
      throw Error(name+'须为 '+min+' 至 '+max+' 的整数');
    return n;
  }

  // JDN identifying the civil day at noon. No clock time or time zone enters.
  function toDay(y,m,d,calendar) {
    const janFeb = div(14-m,12);
    const year = y+4800-janFeb;
    const month = m+12*janFeb-3;
    const base = d+div(153*month+2,5)+365*year+div(year,4);
    return calendar === 'julian' ? base-32083 : base-div(year,100)+div(year,400)-32045;
  }

  function toLabel(jdn,calendar) {
    let years400 = 0;
    let days = jdn+32082;
    if (calendar === 'gregorian') {
      const a = jdn+32044;
      years400 = div(4*a+3,146097);
      days = a-div(146097*years400,4);
    }
    const years4 = div(4*days+3,1461);
    const daysFromMarch = days-div(1461*years4,4);
    const marchMonth = div(5*daysFromMarch+2,153);
    const day = daysFromMarch-div(153*marchMonth+2,5)+1;
    const month = marchMonth+3-12*div(marchMonth,10);
    const year = 100*years400+years4-4800+div(marchMonth,10);
    return [String(year).padStart(4,'0'),String(month).padStart(2,'0'),String(day).padStart(2,'0')].join('-');
  }

  function fromLabel(label,profile) {
    if (typeof label!=='string' || !/^\d{4}-\d{2}-\d{2}$/.test(label)) throw Error('请按 YYYY-MM-DD 填写文献日期');
    let calendar = profile;
    if (Object.hasOwn(profiles,profile)) {
      const [lastOld,firstNew] = profiles[profile];
      if (label>lastOld && label<firstNew) throw Error('此标签落在所选历制改革跳过的日期内');
      calendar = label<=lastOld ? 'julian' : 'gregorian';
    }
    if (!calendars.includes(calendar)) throw Error('未知的民用历制');
    const [year,month,day] = label.split('-').map(Number);
    integer(year,1,9999,'民用年份');
    const jdn = toDay(year,month,day,calendar);
    if (month<1 || month>12 || day<1 || day>31 || toLabel(jdn,calendar)!==label) throw Error('所选历制中没有这个月日');
    return jdn;
  }
  function pair(jdn) {
    return {jdn,weekday:weekdays[mod(jdn,7)],julian:toLabel(jdn,'julian'),gregorian:toLabel(jdn,'gregorian')};
  }
  function easter(year,rule) {
    if (!calendars.includes(rule)) throw Error('请选择儒略或格里教会历算');
    const y = integer(year,rule==='julian'?532:1583,4099,'历算年份');
    // Julian 19-year lunar cycle; Gregorian computus also corrects by century.
    const a = y%19;
    let dayOfMarch;
    if (rule==='julian') {
      const lunar = (19*a+15)%30;
      const sunday = mod(2*(y%4)+4*(y%7)-lunar+34,7);
      dayOfMarch = lunar+sunday+22;
    } else {
      const century = div(y,100);
      const within = y%100;
      const solar = div(century,4);
      const lunar = div(century-div(century+8,25)+1,3);
      const h = mod(19*a+century-solar-lunar+15,30);
      const l = mod(32+2*(century%4)+2*div(within,4)-h-(within%4),7);
      const exception = div(a+11*h+22*l,451);
      dayOfMarch = h+l-7*exception+22;
    }
    return pair(toDay(y,3,dayOfMarch,rule));
  }

  function resolve({year, rule, feast, relation, weekday}) {
    if (!Object.hasOwn(feasts,feast)) throw Error('请选择表列节日');
    if (!['before','after','on'].includes(relation)) throw Error('请选择当日、严格之前或严格之后');
    if (relation!=='on' && !weekdays.includes(weekday)) throw Error('请选择目标星期');
    const anchor = easter(year,rule);
    const feastOffset = feasts[feast][1];
    const feastDay = pair(anchor.jdn+feastOffset);
    const target = weekdays.indexOf(weekday);
    const source = weekdays.indexOf(feastDay.weekday);
    let shift = 0;
    if (relation==='after') shift = mod(target-source,7) || 7;
    if (relation==='before') shift = -(mod(source-target,7) || 7);
    return {year:Number(year),rule,feast,relation,weekday:relation==='on'?null:weekday,
      easter:anchor,feastOffset,feastDay,shift,date:pair(feastDay.jdn+shift)};
  }
  function verify(query) {
    const expected = resolve(query);
    const observed = pair(fromLabel(query.label,query.civil));
    return {...expected, observed,civil:query.civil,inputDate:query.label,
      matches:observed.jdn===expected.date.jdn,fromFeast:observed.jdn-expected.feastDay.jdn,
      discrepancy:observed.jdn-expected.date.jdn};
  }
  function compare(year) {
    integer(year,1583,4099,'两表共同支持的年份');
    const julian = easter(year,'julian'), gregorian = easter(year,'gregorian');
    return {year:Number(year),julian,gregorian,difference:julian.jdn-gregorian.jdn};
  }
  function record(mode,result) {
    return {schema:'paschal-desk/1',mode,assumptions:{
      yearStart:'January 1, CE', dating:'ecclesiastical tables; traditional untransferred feasts',
      dayNumber:'integer JDN at noon', labelPolicy:'continuous Julian and Gregorian labels, including proleptic equivalents',
      source:'https://aa.usno.navy.mil/downloads/c15_usb_online.pdf'
    },result};
  }
  const maxRecordBytes=65536;
  function audit(text) {
    if (typeof text!=='string' || new TextEncoder().encode(text).length>maxRecordBytes)
      throw Error('核年记录超过 64 KiB，或文件不是文本');
    let input;
    try {input=JSON.parse(text)} catch {throw Error('无法读取 JSON，请选择工作表导出的核年记录')}
    if (!input || input.schema!=='paschal-desk/1') throw Error('不支持的核年记录版本');
    if (!['resolve','verify','compare'].includes(input.mode)) throw Error('记录中的工作模式无效');
    const r=input.result;
    if (!r || !Number.isInteger(r.year)) throw Error('记录缺少有效的公元年份');
    let result;
    if (input.mode==='compare') result=compare(r.year);
    else {
      const query={year:r.year,rule:r.rule,feast:r.feast,relation:r.relation,weekday:r.weekday};
      result=input.mode==='verify' ? verify({...query,label:r.inputDate,civil:r.civil}) : resolve(query);
    }
    const computed=record(input.mode,result);
    const differences=[];
    // Only traverse the bounded canonical schema; an imported object is never code.
    const plain=value=>value!==null && typeof value==='object' && !Array.isArray(value);
    const describe=value=>value===undefined?'（缺少字段）':plain(value)?'（对象）':Array.isArray(value)?'（数组）':value;
    function check(stored,fresh,path) {
      if (plain(stored) && plain(fresh)) {
        for (const key of new Set([...Object.keys(fresh),...Object.keys(stored)])) {
          check(Object.hasOwn(stored,key)?stored[key]:undefined,
            Object.hasOwn(fresh,key)?fresh[key]:undefined,path?path+'.'+key:key);
        }
      } else if (stored!==fresh) differences.push({path,stored:describe(stored),computed:describe(fresh)});
    }
    check(input,computed,'');
    return {consistent:differences.length===0,computed,differences};
  }
  return {weekdays,dayNames,feasts,fromLabel,pair,easter,resolve,verify,compare,record,audit,maxRecordBytes};
})();
if (typeof module!=='undefined' && module.exports) module.exports = Paschal;
