// Listening with the original audio (YouTube) in step with the lyric lines: stamping, jumping, looping, following.
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {JSDOM}=require('jsdom');
const songs=path.resolve(__dirname,'../songs');
const read=f=>fs.readFileSync(path.join(songs,f),'utf8');
const core=read('reader.js'),study=read('study.js');
const wait=ms=>new Promise(r=>setTimeout(r,ms));
let checks=0;const ok=(c,m)=>{assert(c,m);checks++;};const eq=(a,b,m)=>{assert.equal(a,b,m);checks++;};
const API='script[src="https://www.youtube.com/iframe_api"]';

// A stand-in for the YouTube IFrame API: the test moves the clock and reads what the page asked for.
function fakeYouTube(w,{error}={}){
  const made=[];
  w.YT={Player:class{
    constructor(el,o){this.o=o;this.t=0;this.state=-1;this.destroyed=false;made.push(this);const f=w.document.createElement('iframe');f.title='YouTube';el.replaceWith(f);
      setTimeout(()=>error?o.events.onError({data:error}):o.events.onReady({target:this}),0);}
    getCurrentTime(){return this.t;}
    seekTo(t){this.t=t;}
    playVideo(){this.state=1;this.o.events.onStateChange({data:1});}
    pauseVideo(){this.state=2;this.o.events.onStateChange({data:2});}
    destroy(){this.destroyed=true;}
  }};
  return made;
}
async function boot(file,{storage,yt=true,error}={}){
  const html=read(file);
  const dom=new JSDOM(html,{url:'https://example.test/songs/'+file,runScripts:'outside-only'});
  const w=dom.window;
  w.SONG_PARTS=JSON.parse(html.match(/window.SONG_PARTS=(\[[^;]+\]);/)[1].replace(/'/g,'"'));
  w.HTMLElement.prototype.scrollIntoView=function(){};
  w.fetch=async url=>({ok:true,text:async()=>read(url.split('?')[0])});
  w.console.error=()=>{};
  if(storage)for(const [k,v] of Object.entries(storage))w.localStorage.setItem(k,JSON.stringify(v));
  const made=yt?fakeYouTube(w,{error}):null;
  w.eval(core);w.eval(study);
  for(let i=0;i<50&&w.document.querySelector('.loading');i++)await wait(10);
  return {dom,w,d:w.document,made};
}
const saved=w=>JSON.parse(w.localStorage.getItem('tamil-song-study-v1'))['01'];
const submit=(w,d,value)=>{d.querySelector('#youtube-url').value=value;d.querySelector('.youtube-form').dispatchEvent(new w.Event('submit',{cancelable:true}));};
const byText=(d,text)=>[...d.querySelectorAll('.listen-panel button')].find(b=>b.textContent.startsWith(text));

(async()=>{
  // 1. Links: only YouTube video links are accepted; nothing external loads without a valid link.
  {
    const {w,d}=await boot('01-vaazhndhu-paaru.html',{yt:false});
    ok(!d.querySelector(API),'no YouTube script on a plain visit');
    for(const bad of ['https://evil.test/watch?v=abcdefghijk','https://youtube.com.evil.test/watch?v=abcdefghijk','http://www.youtube.com/watch?v=abcdefghijk','https://www.youtube.com/watch?v=short','https://user:pw@www.youtube.com/watch?v=abcdefghijk','https://www.youtube.com/playlist?list=abcdefghijk','javascript:alert(1)']){
      submit(w,d,bad);eq(d.querySelector('#youtube-url').getAttribute('aria-invalid'),'true',bad+' is rejected');ok(!d.querySelector(API),bad+' loads nothing');
    }
    submit(w,d,'https://youtu.be/abcdefghijk?si=x');
    ok(d.querySelector(API),'a valid link loads the official IFrame API');
    eq(d.querySelectorAll(API).length,1,'the API script is added once');
    eq(saved(w).youtube.id,'abcdefghijk','the video is remembered for this song');
    eq(d.body.dataset.studyMode,'listen','the video opens in the listening view');
    w.close();
  }
  for(const [url,id] of [['https://www.youtube.com/watch?v=Ab_cd-EF012&t=30','Ab_cd-EF012'],['https://music.youtube.com/watch?v=abcdefghijk','abcdefghijk'],['https://m.youtube.com/watch?v=abcdefghijk','abcdefghijk'],['https://www.youtube.com/shorts/abcdefghijk','abcdefghijk'],['https://www.youtube.com/embed/abcdefghijk','abcdefghijk']]){
    const {w,d,made}=await boot('01-vaazhndhu-paaru.html');submit(w,d,url);await wait(5);
    eq(made.length&&made[0].o.videoId,id,url+' gives the video id');eq(made[0].o.host,'https://www.youtube-nocookie.com','privacy-enhanced host');
    eq(made[0].o.playerVars.playsinline,1,'plays inline on iPhone');w.close();
  }

  // 2. Stamping, jumping, looping and following.
  {
    const {w,d,made}=await boot('01-vaazhndhu-paaru.html');
    submit(w,d,'https://www.youtube.com/watch?v=abcdefghijk');await wait(5);
    const p=made[0],select=d.querySelector('#listen-line');
    ok(!d.querySelector('.sync-bar').hidden,'controls appear when the player is ready');
    ok(d.querySelector('.yt-player iframe'),'the player sits in the listening view');
    eq(d.querySelectorAll('.listen-stage button').length,1,'the lyric card keeps one control');
    ok(byText(d,'▶ この行から').disabled&&byText(d,'🔁').disabled,'jump and loop wait for a stamp');
    p.playVideo();
    const stamp=d.querySelector('.sync-stamp');
    [[2.04,0],[8.46,1],[15,2],[21.5,3]].forEach(([t,line])=>{p.t=t;eq(select.value,String(line),'stamping line '+(line+1));stamp.click();});
    eq(JSON.stringify(saved(w).youtube.t),JSON.stringify({0:2,1:8.5,2:15,3:21.5}),'stamps are saved to a tenth of a second');
    eq(select.value,'4','each stamp moves to the next line');
    ok(d.querySelector('.sync-message').textContent.includes('4行目'),'the stamp is confirmed');
    // Following: the line moves when the song crosses a stamped start.
    const follow=d.querySelector('#sync-follow');follow.checked=true;follow.dispatchEvent(new w.Event('change'));
    p.t=9;await wait(260);eq(select.value,'1','the lines follow the song');
    p.t=16;await wait(260);eq(select.value,'2','and keep following');
    // A line chosen by hand moves the song there while following.
    d.querySelector('.line-controls button').click();eq(select.value,'1');eq(p.t,8.5,'going back a line jumps the song to that line');
    await wait(260);eq(select.value,'1','following does not pull the learner away');
    d.dispatchEvent(new w.KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}));eq(p.t,15,'arrow keys jump the song too');
    // Jump to a line.
    p.t=40;byText(d,'▶ この行から').click();eq(p.t,15,'▶ starts the song at this line');eq(p.state,1,'and plays');
    // Loop: from this line's start to the next stamped start.
    const loop=byText(d,'🔁');loop.click();eq(loop.getAttribute('aria-pressed'),'true','loop is on');
    p.t=21.6;await wait(260);eq(p.t,15,'the loop returns to the line start');eq(select.value,'2','the loop keeps the line');
    loop.click();eq(loop.getAttribute('aria-pressed'),'false','loop turns off');
    // Unstamped line: loop stops and jump is unavailable.
    select.value='6';select.dispatchEvent(new w.Event('change'));ok(byText(d,'▶ この行から').disabled,'no jump without a stamp');
    // Adjusting a stamp.
    select.value='1';select.dispatchEvent(new w.Event('change'));
    byText(d,'+0.5秒').click();eq(saved(w).youtube.t[1],9,'nudging later');byText(d,'−0.5秒').click();byText(d,'−0.5秒').click();eq(saved(w).youtube.t[1],8,'nudging earlier');
    eq(p.t,8,'a nudge plays from the new start');
    byText(d,'この行の時刻を消す').click();ok(!(1 in saved(w).youtube.t),'one stamp can be removed');
    const clear=byText(d,'すべての時刻を消す');clear.click();ok(Object.keys(saved(w).youtube.t).length>0,'clearing all needs a second press');
    clear.click();eq(Object.keys(saved(w).youtube.t).length,0,'all stamps cleared');
    // Tamil TTS and the song do not overlap.
    p.playVideo();d.querySelector('.listen-stage t').click();eq(p.state,2,'tapping Tamil pauses the video');
    // Taking the video away.
    byText(d,'動画を外す').click();ok(p.destroyed&&!saved(w).youtube,'the video can be removed');ok(d.querySelector('.sync-bar').hidden,'controls hide');
    const ids=[...d.querySelectorAll('[id]')].map(n=>n.id);eq(new Set(ids).size,ids.length,'IDs stay unique');
    w.close();
  }

  // 3. A saved video waits for a tap; its stamps come back and following starts on.
  {
    const store={'tamil-song-study-v1':{'01':{line:0,youtube:{id:'abcdefghijk',t:{0:2,1:8.5,2:15}}}}};
    const {w,d,made}=await boot('01-vaazhndhu-paaru.html',{storage:store,yt:false});
    ok(!d.querySelector(API),'a saved video does not load by itself');
    const resume=d.querySelector('.sync-resume');ok(resume&&resume.textContent.includes('3'),'a button offers the saved video with its stamps');
    eq(d.querySelector('#youtube-url').value,'https://www.youtube.com/watch?v=abcdefghijk','the saved link is shown');
    const made2=fakeYouTube(w);resume.click();await wait(5);
    eq(made2.length,1,'the tap loads the player');ok(d.querySelector('#sync-follow').checked,'following starts on when two or more lines are stamped');
    ok(!byText(d,'▶ この行から').disabled,'saved stamps work at once');
    // Loading the same video again keeps the stamps; a different video starts fresh.
    submit(w,d,'https://youtu.be/abcdefghijk');await wait(5);eq(Object.keys(saved(w).youtube.t).length,3,'same video keeps its stamps');
    submit(w,d,'https://youtu.be/bcdefghijkl');await wait(5);eq(Object.keys(saved(w).youtube.t).length,0,'a new video starts without stamps');
    ok(made2[0].destroyed,'the old player is closed');
    w.close();
  }

  // 4. Embedding refused, and blocked storage.
  {
    const {w,d}=await boot('01-vaazhndhu-paaru.html',{error:150});submit(w,d,'https://youtu.be/abcdefghijk');await wait(5);
    ok(d.querySelector('.sync-message').textContent.includes('許可されていません'),'a video that refuses embedding explains what to do');w.close();
  }
  {
    const html=read('01-vaazhndhu-paaru.html');const dom=new JSDOM(html,{url:'https://example.test/songs/01-vaazhndhu-paaru.html',runScripts:'outside-only'});const w=dom.window;
    w.SONG_PARTS=JSON.parse(html.match(/window.SONG_PARTS=(\[[^;]+\]);/)[1].replace(/'/g,'"'));w.HTMLElement.prototype.scrollIntoView=function(){};
    w.fetch=async url=>({ok:true,text:async()=>read(url.split('?')[0])});w.console.error=()=>{};
    Object.defineProperty(w,'localStorage',{get(){throw new Error('blocked');}});const made=fakeYouTube(w);
    w.eval(core);w.eval(study);for(let i=0;i<50&&w.document.querySelector('.loading');i++)await wait(10);
    submit(w,w.document,'https://youtu.be/abcdefghijk');await wait(5);made[0].playVideo();made[0].t=3;w.document.querySelector('.sync-stamp').click();
    eq(w.document.querySelector('#listen-line').value,'1','stamping still works when storage is blocked');w.close();
  }
  console.log('Song sync passed: '+checks+' assertions — link validation, explicit loading, stamping, following, jumping, looping, adjusting, saved stamps, refused embeds');
})().catch(e=>{console.error(e);process.exit(1);});
