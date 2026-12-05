// 形から聴く (songs/rules.html): generated data, lyric alignment, rule cards, drill, and song-page chips.
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const {JSDOM}=require('jsdom');
const root=path.resolve(__dirname,'..');
const songs=path.join(root,'songs');
const read=f=>fs.readFileSync(path.join(songs,f),'utf8');
const core=read('reader.js'),study=read('study.js'),dataSrc=read('rules-data.js'),rulesSrc=read('rules.js'),rulesHtml=read('rules.html');
const delay=()=>new Promise(r=>setTimeout(r,10));
const flat=s=>String(s).normalize('NFC').replace(/[\s/]+/g,'');
let checks=0;const ok=(cond,msg)=>{assert(cond,msg);checks++;};const eq=(a,b,msg)=>{assert.equal(a,b,msg);checks++;};

// 1. The data file is exactly what the generator makes from the lessons and the spec.
execFileSync('python3',[path.join(root,'tools/songs/build_rules.py'),'--check'],{stdio:'pipe'});checks++;
// Lessons of the Tamil grammar course (tamil/index.html sections #l0…), the target of each rule's link.
const grammarLessons=new Set([...fs.readFileSync(path.join(root,'tamil/index.html'),'utf8').matchAll(/<section class="lesson" id="l(\d+)"/g)].map(m=>Number(m[1])));
ok(grammarLessons.size>=15,'the grammar course has its lessons');
const D=(()=>{const w={};new Function('window',dataSrc)(w);return w.SONG_RULES;})();
eq(D.songs.length,10,'ten songs');
eq(D.parts.map(p=>p[0]).join(),'noun,link,end','three parts in deductive order');
const kindRule={};
D.rules.forEach(([id,part,title,core,steps,ch,kinds])=>{
  ok(D.parts.some(p=>p[0]===part),id+' belongs to a part');
  ok(title&&core&&steps.length>=2,id+' has a core and at least two decision steps');
  ok(Array.isArray(ch)&&ch.every(n=>Number.isInteger(n)&&grammarLessons.has(n)),id+' grammar lessons exist in tamil/');
  kinds.forEach(k=>{ok(!kindRule[k],k+' belongs to one rule only');kindRule[k]=id;});
});
eq(Object.keys(kindRule).sort().join(),Object.keys(D.kinds).sort().join(),'every kind has a rule and a label');
Object.entries(D.kinds).forEach(([k,[label,cue]])=>ok(label&&cue&&cue.includes('→'),k+' has a label and a decision cue'));
const seen=new Set();
D.items.forEach(([kind,song,line,ta,roman,info,right,at])=>{
  const key=song+':'+line;
  ok(D.kinds[kind]&&D.songs.some(s=>s[0]===song),key+' kind and song exist');
  ok(D.lines[key],key+' line text is shipped');
  ok(!seen.has(key+':'+ta),key+' '+ta+' is assigned once');seen.add(key+':'+ta);
  ok(Array.isArray(info)&&info.some(([,v])=>v),key+' '+roman+' keeps its analysis row');
  // The marked span is the lyric form itself; a pulli-final form may surface with a vowel sign.
  const hit=D.lines[key][0].slice(at[0],at[1]);
  ok(hit===ta||(ta.endsWith('்')&&hit.length===ta.length&&hit.startsWith(ta.slice(0,-1))&&/[ா-ௌ]$/.test(hit)),key+' marks '+ta+' (got '+hit+')');
  ok(right===''||D.lines[key][0].includes(right),key+' right neighbour comes from the same line');
});
// negadhe: pōgādhē is the only -ādhē lyric with an analysis row (vāḻādhē in 07-c has none, and its subject is flagged in the lesson).
const singleExample=new Set(['negadhe']);
Object.keys(D.kinds).forEach(k=>ok(D.items.filter(i=>i[0]===k).length>=(singleExample.has(k)?1:2),k+' has enough lyric examples'));
D.families.forEach(([id,label,kinds,re])=>kinds.forEach(k=>ok(D.items.some(i=>i[0]===k&&(!re||new RegExp(re).test(i[4]))),'drill '+id+' can ask '+k)));

// 2. Wiring: one data version everywhere, and the same study.css as the song pages.
const ver=rulesHtml.match(/rules-data\.js\?v=([\d-]+)/)[1];
eq(study.match(/RULES_SRC='rules-data\.js\?v=([\d-]+)'/)[1],ver,'study.js loads the same rules-data version as rules.html');
const cssVer=rulesHtml.match(/study\.css\?v=([\d-]+)/)[1];
fs.readdirSync(songs).filter(f=>f.endsWith('.html')&&read(f).includes('study.css')).forEach(f=>eq(read(f).match(/study\.css\?v=([\d-]+)/)[1],cssVer,f+' uses the current study.css'));
ok(read('index.html').includes('href="rules.html"'),'song library links to 形から聴く');
ok(read('learning-map.html').includes('href="rules.html"'),'learning map links to 形から聴く');

function speechMock(w,log){
  w.SpeechSynthesisUtterance=class{constructor(t){this.text=t;}};
  w.speechSynthesis={speak(u){log.push(u);},cancel(){},getVoices(){return [{lang:'ta-IN',name:'Tamil'}];}};
}
async function bootSong(file,withRules){
  const html=read(file);
  const dom=new JSDOM(html,{url:'https://example.test/songs/'+file,runScripts:'outside-only'});
  const w=dom.window;
  w.SONG_PARTS=JSON.parse(html.match(/window.SONG_PARTS=(\[[^;]+\]);/)[1].replace(/'/g,'"'));
  w.HTMLElement.prototype.scrollIntoView=function(){};
  w.fetch=async url=>({ok:true,text:async()=>read(url.split('?')[0])});
  w.console.error=()=>{};
  if(withRules)w.eval(dataSrc);
  w.eval(core);w.eval(study);
  for(let i=0;i<50&&w.document.querySelector('.loading');i++)await delay();
  return dom;
}

(async()=>{
  // 3. Song pages: the generated line numbers are the page's #lyric-N order, and each line shows its forms.
  const lineCount={},allText=[];
  for(const [num,stem] of D.songs){
    const dom=await bootSong(stem+'.html',true);const w=dom.window,d=w.document;
    const lines=[...d.querySelectorAll('#songMain .line[id]')];lineCount[num]=lines.length;
    lines.forEach((l,i)=>{eq(l.id,'lyric-'+(i+1),stem+' line ids follow the page order');allText.push(flat(l.querySelector('.ta')?.textContent||''));});
    Object.entries(D.lines).filter(([k])=>k.startsWith(num+':')).forEach(([k,[ta]])=>{
      const i=Number(k.split(':')[1]);ok(lines[i],k+' exists on the page');eq(flat(lines[i].querySelector('.ta').textContent),flat(ta),k+' is the same lyric on the page');
    });
    const mine=D.items.filter(it=>it[1]===num);
    eq(d.querySelectorAll('#songMain .line[id] .rule-chip').length,mine.length,stem+' shows every form as a chip');
    mine.forEach(it=>{
      const chips=[...lines[it[2]].querySelectorAll('.rule-chip')];
      ok(chips.some(a=>a.getAttribute('href')==='rules.html#r-'+kindRule[it[0]]&&a.querySelector('[lang=ta]').textContent===it[3]),stem+' line '+(it[2]+1)+' links '+it[3]+' to its rule');
    });
    // Chips are links before the line's own button; the listening clone hides them with the translation.
    lines.forEach(l=>{const c=l.querySelector(':scope>.rule-chips');if(c)ok(c.nextElementSibling&&c.nextElementSibling.matches('button.study-button'),stem+' chips sit before the line button');});
    const withChips=lines.findIndex(l=>l.querySelector('.rule-chips'));
    const select=d.querySelector('#listen-line');select.value=String(withChips);select.dispatchEvent(new w.Event('change'));
    const stageChips=d.querySelector('.listen-stage .rule-chips');
    ok(stageChips&&stageChips.hidden,stem+' listening hides forms until the meaning is revealed');
    eq(d.querySelectorAll('.listen-stage button').length,1,stem+' chips add no controls to the listening stage');
    d.querySelector('.listen-stage button').click();ok(!d.querySelector('.listen-stage .rule-chips').hidden,stem+' revealing shows the forms');
    ok([...d.querySelectorAll('.study-jumps a')].some(a=>a.getAttribute('href')==='rules.html'),stem+' study jumps include 形から聴く');
    const ids=[...d.querySelectorAll('[id]')].map(n=>n.id);eq(new Set(ids).size,ids.length,stem+' chips never duplicate IDs');
    w.close();
  }
  // Data that arrives after the first line is shown still reaches the listening stage.
  {
    const dom=await bootSong(D.songs[0][1]+'.html',false);const w=dom.window,d=w.document;
    ok(!d.querySelector('.rule-chip'),'no chips before the data loads');
    const script=d.querySelector('script[src^="rules-data.js"]');ok(script,'study.js requests rules-data.js lazily');
    w.eval(dataSrc);script.onload();
    ok(d.querySelector('.listen-stage .rule-chips')?.hidden,'late data adds hidden chips to the current line');
    ok(d.querySelectorAll('#songMain .line[id] .rule-chip').length>0,'late data adds chips to the lyrics');
    w.close();
  }

  // 4. The sorting table only quotes forms that are in the lyrics.
  const page=new JSDOM(rulesHtml,{url:'https://example.test/songs/rules.html',runScripts:'outside-only'});
  [...page.window.document.querySelectorAll('#sort td t')].forEach(t=>ok(allText.some(l=>l.includes(flat(t.textContent))),'sorting table form '+t.textContent+' is in a lyric'));
  page.window.close();

  // 5. The rules page: cards, examples, links, speech and the drill.
  async function bootRules(options={}){
    const dom=new JSDOM(rulesHtml,{url:'https://example.test/songs/rules.html'+(options.hash||''),runScripts:'outside-only'});
    const w=dom.window,log=[];
    if(options.storage)for(const [k,v] of Object.entries(options.storage))w.localStorage.setItem(k,JSON.stringify(v));
    if(options.blocked)Object.defineProperty(w,'localStorage',{get(){throw new Error('blocked');}});
    w.HTMLElement.prototype.scrollIntoView=function(){};w.HTMLElement.prototype.focus=function(){};
    // Seeded random numbers keep the drill checks repeatable.
    let seed=options.seed||12345;w.Math.random=()=>((seed=(seed*1103515245+12345)%2147483648)/2147483648);
    speechMock(w,log);w.eval(dataSrc);w.eval(rulesSrc);
    return {dom,w,d:w.document,log};
  }
  const {w,d,log}=await bootRules({storage:{'tamil-song-display-v1':{slow:true}}});
  ok(!d.querySelector('#rulesBody .loading'),'loading card is replaced');
  eq(d.querySelectorAll('.rule-card').length,D.rules.length,'one card per rule');
  eq(d.querySelectorAll('.ex').length,D.items.length,'every lyric example is on the page');
  D.rules.forEach(([id,,,core,steps,ch])=>{
    const card=d.getElementById('r-'+id);ok(card,'card r-'+id);
    eq(card.querySelector('.rule-core mark').textContent,core,id+' core first');
    eq(card.querySelectorAll('.rule-steps li').length,steps.length,id+' decision steps');
    const tb=[...card.querySelectorAll('a[href^="../tamil/"]')].map(a=>a.getAttribute('href'));
    eq(tb.join(),ch.map(n=>'../tamil/?v=20261129-01#l'+n).join(),id+' grammar-course links match its lessons');
  });
  d.querySelectorAll('.ex-song').forEach(a=>{
    const [file,hash]=a.getAttribute('href').split('#');const n=Number(hash.replace('lyric-',''));
    const song=D.songs.find(s=>s[1]+'.html'===file);ok(song&&n>=1&&n<=lineCount[song[0]],a.getAttribute('href')+' opens an existing lyric line');
  });
  d.querySelectorAll('#rulesToc a').forEach(a=>ok(d.getElementById(a.getAttribute('href').slice(1)),'contents link '+a.textContent+' has a target'));
  const ids=[...d.querySelectorAll('[id]')].map(n=>n.id);eq(new Set(ids).size,ids.length,'rules page IDs are unique');
  // "Show more" toggles the hidden examples.
  const more=d.querySelector('.ex-more');const rest=more.previousElementSibling;ok(rest.hidden,'extra examples start folded');
  more.click();ok(!rest.hidden&&more.getAttribute('aria-expanded')==='true','extra examples open');
  // Tapping Tamil reads only the Tamil, in ta-IN, at the saved slow rate.
  const ex=d.querySelector('.ex .ex-ta');ex.click();
  const u=log.at(-1);eq(u.text,ex.textContent.replace(/\s+/g,' ').trim(),'tap reads the lyric line');eq(u.lang,'ta-IN');eq(u.rate,.65,'slow preference from the song pages');
  ok(ex.classList.contains('is-speaking'),'the line being read is highlighted');
  // Drill: answer, feedback, persistence, next question speaks.
  const stage=d.getElementById('drillStage'),fam=d.getElementById('drillFamily');
  eq(fam.options.length,D.families.length+1,'drill offers every family and a mix');
  fam.value='la';fam.dispatchEvent(new w.Event('change'));
  eq([...stage.querySelectorAll('.drill-option')].map(b=>b.dataset.kind).join(),'loc,neg','-la drill asks place vs negation');
  ok(/la$/.test(stage.querySelector('.drill-q b').textContent),'-la drill asks only words ending in -la');
  const answer=k=>[...stage.querySelectorAll('.drill-option')].find(b=>b.dataset.kind===k);
  const roman=stage.querySelector('.drill-q b').textContent;
  const item=D.items.find(i=>i[4]===roman&&['loc','neg'].includes(i[0]));
  answer(item[0]).click();
  ok(stage.querySelector('.drill-feedback.is-right'),'right answer is confirmed');
  ok(stage.querySelector('.drill-feedback').textContent.includes(D.kinds[item[0]][1]),'feedback states the decision cue');
  ok([...stage.querySelectorAll('.drill-option')].every(b=>b.disabled),'options lock after answering');
  let saved=JSON.parse(w.localStorage.getItem('tamil-song-rules-v1'));
  eq(saved.stats[item[0]][0],1,'right answers are saved per form');eq(saved.prefs.family,'la','family choice is saved');
  ok(stage.querySelector('.drill-feedback a[href="#r-'+kindRule[item[0]]+'"]'),'feedback links to the rule');
  const before=log.length;stage.querySelector('.drill-feedback button.primary').click();
  ok(log.length===before+1&&stage.querySelector('.drill-line .ex-ta'),'next question reads its line');
  eq(log.at(-1).text,stage.querySelector('.drill-line .ex-ta').textContent,'the spoken line is the shown line');
  // Wrong answer is recorded and the right option is shown.
  const now=D.items.find(i=>i[4]===stage.querySelector('.drill-q b').textContent&&['loc','neg'].includes(i[0]));
  answer(now[0]==='loc'?'neg':'loc').click();
  ok(stage.querySelector('.drill-feedback.is-wrong')&&answer(now[0]).classList.contains('correct'),'wrong answer shows the right one');
  saved=JSON.parse(w.localStorage.getItem('tamil-song-rules-v1'));eq(saved.stats[now[0]][1],1,'wrong answers are saved per form');
  ok(d.querySelector('#drillStats li'),'per-form results are listed');
  // Ear mode hides the lyric until the answer.
  const ear=d.getElementById('drillEar');ear.checked=true;ear.dispatchEvent(new w.Event('change'));
  stage.querySelector('.drill-feedback button.primary').click();
  ok(!stage.querySelector('.drill-line .ex-ta')&&stage.querySelector('.drill-word'),'ear mode hides the lyric line');
  stage.querySelector('.drill-option').click();ok(stage.querySelector('.drill-line .ex-ta'),'the lyric appears after answering');
  // Every family, many times: the asked word always matches the family and its answer is among the options.
  for(const [id,,kinds,re] of D.families){
    fam.value=id;fam.dispatchEvent(new w.Event('change'));const asked=new Set();
    for(let i=0;i<60;i++){
      const r=stage.querySelector('.drill-q b').textContent,opts=[...stage.querySelectorAll('.drill-option')].map(b=>b.dataset.kind);
      ok(!re||new RegExp(re).test(r),id+' asks '+r);ok(opts.every(k=>kinds.includes(k)),id+' options stay in the family');
      ok(D.items.some(it=>it[4]===r&&opts.includes(it[0])),id+' '+r+' has its answer among the options');
      asked.add(r);stage.querySelector('.drill-option').click();stage.querySelector('.drill-feedback button.primary').click();
    }
    ok(asked.size>=Math.min(6,new Set(D.items.filter(it=>kinds.includes(it[0])&&(!re||new RegExp(re).test(it[4]))).map(it=>it[4])).size),id+' varies its questions');
  }
  d.querySelector('#drillStats button').click();ok(!d.querySelector('#drillStats li'),'results can be cleared');
  w.close();
  // Saved preferences come back; blocked storage keeps the page usable.
  const again=await bootRules({storage:{'tamil-song-rules-v1':{prefs:{family:'neg',ear:true,slow:false},stats:{neg:[0,3]}}}});
  eq(again.d.getElementById('drillFamily').value,'neg','saved family restored');ok(again.d.getElementById('drillEar').checked,'saved ear mode restored');
  ok(again.d.querySelector('#drillStats li'),'saved results restored');again.w.close();
  const blocked=await bootRules({blocked:true});
  eq(blocked.d.querySelectorAll('.rule-card').length,D.rules.length,'blocked storage still renders the rules');
  blocked.d.querySelector('.drill-option').click();ok(blocked.d.querySelector('.drill-feedback'),'blocked storage still runs the drill');blocked.w.close();
  const deep=await bootRules({hash:'#r-neg'});ok(deep.d.getElementById('r-neg'),'deep link target exists');deep.w.close();
  console.log('Song rules passed: '+checks+' assertions — '+D.items.length+' lyric examples, '+Object.keys(D.kinds).length+' forms, '+D.rules.length+' rules, drill and song-page chips');
})().catch(e=>{console.error(e);process.exitCode=1;});
