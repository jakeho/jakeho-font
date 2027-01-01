// Offline screenshots of the actual static TTFs. No proof page is written.
const {chromium}=require('playwright');
const {readFileSync,mkdirSync}=require('node:fs');
const assert=require('node:assert/strict');
const version='0.875', out='output/Jakeho '+version, dir=out+'/Screenshots';
const renderDir=process.argv.includes('--check')?'tmp':dir;
const fonts={D2:'sources/D2CodingLigature.ttf',Code:out+'/Static/JakehoCode-Regular.ttf',
 CodeBold:out+'/Static/JakehoCode-Bold.ttf'};
for(const s of ['Daily','Formal']){
 for(const w of ['Thin','Regular','Bold'])fonts[s+w]=out+'/Static/Jakeho'+s+'-'+w+'.ttf';
}
const css=`
*{box-sizing:border-box}
body{margin:0;background:#fbfaf7;color:#1d2d38;font:14px -apple-system,BlinkMacSystemFont,sans-serif}
main{width:966px;padding:32px 42px 29px}
header{display:flex;align-items:baseline;justify-content:space-between;padding-bottom:17px;border-bottom:1px solid #a4b1b4}
h1,h2{font-family:Georgia,serif;font-weight:normal;margin:0}
h1{font-size:34px;letter-spacing:-.6px}
header span,.note{font-size:13px;color:#576670;font-weight:500}
h2{font-size:25px;color:var(--accent);padding:17px 0 8px}
section+section{margin-top:15px;border-top:1px solid #a4b1b4}
.row{display:grid;grid-template-columns:134px 1fr;align-items:center;padding:13px 0}
.row+.row{border-top:1px solid #dee1dc}
.label{font-size:14px;font-weight:600;color:var(--accent)}
.label small{display:block;font-size:12px;color:#67747a;margin-top:4px;font-weight:400}
.sample{min-width:0;font-size:23px;line-height:1.5;white-space:pre;font-synthesis:none;font-feature-settings:"calt" 1,"liga" 1}
.sample div{width:max-content}
.under{padding:12px 0 0;border-top:1px solid #a4b1b4;font-size:13px;color:#53636c;line-height:1.5}
.tight .row{padding:12px 0}
.tight .sample{font-size:21px}
.read .sample{font-size:15px;line-height:1.56;white-space:pre-wrap;overflow-wrap:anywhere}
.read .sample div{width:699px}
.read .row{padding:15px 0}
.gridbox{position:relative;background-image:linear-gradient(to right,#dce1dc 1px,transparent 1px);background-size:10px 100%;width:681px}
.code .sample{font-size:20px;line-height:1.5}
.code .row{grid-template-columns:174px 1fr;padding:15px 0}
.code .row:last-child{padding-bottom:11px}
.code .off{font-feature-settings:"calt" 0,"liga" 0}
.code .dim{color:#53807a}
.code .guide{position:absolute;top:0;bottom:0;width:1px;background:#d38a50;opacity:.86}
`;
const header=(title,meta)=>'<header><h1>'+title+'</h1><span>'+meta+'</span></header>';
const label=(title,detail)=>'<div class="label">'+title+(detail?'<small>'+detail+'</small>':'')+'</div>';
const text=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const sample=(font,lines,extra='',guides='')=>'<div class="sample '+extra+'" style="font-family:'+font+'">'+lines.map(line=>'<div>'+text(line)+'</div>').join('')+guides+'</div>';
function prose(mode){
 const read=mode==='read',weights=mode==='tight';
 let html=header(weights?'Thin, Regular & Bold':read?'Reading at 15 px':'Letters & numbers',
    weights?'Proportional  /  21 px':read?'Regular  /  699 px text width':'Regular  /  23 px');
 for(const s of ['Daily','Formal']){
  html+='<section style="--accent:'+(s==='Daily'?'#05695f':'#904d49')+'"><h2>Jakeho '+s+'</h2>';
  for(const w of (weights?['Thin','Regular','Bold']:['Regular'])){
   const lines=read?['Use the web features explorer to discover new features and APIs and stay up-to-date with changes.',
    '얇은 시집을 펼쳐 몇 쪽 읽다가 마음에 든 구절을 공책에 옮겨 적었어요.',
    '산들바람이 스치는 골목길마다 새로운 시선이 머뭅니다. 단락이 길어질 때 모바일 화면에서 어떻게 접히는지, 버튼과의 간격이 답답하지 않은지 살펴보세요.']:
    weights?['Will it fit?  A little more room for WWW.  0123456789','오늘 오후 3시, 서울역에서 만나요.   Hello, Seoul!']:
    ['Will it fit?  A million little things.  11:11 vs 08:28','서울의 아침, 7시 30분.  Hello, Seoul!  0123456789'];
   const detail=weights?({Thin:100,Regular:400,Bold:700}[w]):version;
   html+='<div class="row">'+label(w,detail)+sample(s+w,lines)+'</div>';
  }
  html+='</section>';
 }
 html+='<div class="under">'+(weights?'Each weight keeps the same letter spacing and line length.':read?'Daily and Formal use the same text size and column width.':'Letters and numerals have proportional spacing. Hangul syllables occupy 0.904 em each.')+'</div>';
 return '<main class="'+mode+'">'+html+'</main>';
}
function code(){
 const lines=['const names = ["Jake", "서울", "한글"];','const pick = (i) => names[i] ?? "guest";','if (i >= 0 && i !== 2) {','  print(pick(i));  // 오늘의 메모','}'];
 let html=header('Jakeho Code',version+'  /  20 px  /  10 px per column');
 html+='<section style="--accent:#05695f">';
 for(const [font,lbl,detail] of [['Code','Regular','400'],['CodeBold','Bold','700'],['D2','D2Coding','Ligature']]){
  html+='<div class="row">'+label(lbl,detail)+sample(font,lines)+'</div>';
 }
 html+='</section><section style="--accent:#05695f"><h2>Column alignment</h2>';
 const aligned=['iiii   |  1111   |  서울   |  amount = 11.11','WWWW   |  8888   |  ABCD   |  amount = 88.88','한글   |  2026   |  東京   |  amount = 42.00'];
 const rules=[7,17,27].map(i=>'<i class="guide" style="left:'+i*10+'px"></i>').join('');
 html+='<div class="row">'+label('Regular','400')+sample('Code',aligned,'gridbox',rules)+'</div>';
 html+='<div class="row">'+label('Bold','700')+sample('CodeBold',aligned,'gridbox',rules)+'</div>';
 html+='</section><section style="--accent:#05695f"><h2>Coding ligatures</h2>';
 for(const [font,state,modifier] of [['Code','Regular · Off','off'],['Code','Regular · On','on'],['CodeBold','Bold · On','on']]){
  html+='<div class="row">'+label(state,'')+sample(font,['==   !=   ===   !==   <=   >=   ->   =>   <=>   &&   ||   ++   ??'],modifier)+'</div>';
 }
 return '<main class="code">'+html+'</section></main>';
}
(async()=>{
 mkdirSync(renderDir,{recursive:true});
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--no-first-run']});
 try{
 const page=await b.newPage({offline:true,viewport:{width:966,height:1500},deviceScaleFactor:renderDir===dir?2:1});
 await page.setContent('<!doctype html><html lang="en"><meta charset="utf-8"><style>'+css+'</style><body></body></html>');
 for(const [name,file] of Object.entries(fonts)){
   const base64=readFileSync(file).toString('base64');
   await page.evaluate(async ([name,bytes])=>{
     const f=await new FontFace(name,'url(data:font/ttf;base64,'+bytes+')').load();
     document.fonts.add(f);
   },[name,base64]);
 }
 for (const [file,content] of [['Letters',prose('normal')],['Weights',prose('tight')],['Reading',prose('read')],['Code',code()]]){
  const info=await page.evaluate(async html=>{
   document.body.innerHTML=html;
   await document.fonts.ready;
   const tops=[...document.querySelectorAll('.sample>div')].map(d=>d.getBoundingClientRect().right);
   const ink=(name,str)=>{
    const span=document.createElement('span');span.style='white-space:pre;font:20px '+name;
    span.textContent=str;document.body.appendChild(span);const n=span.getBoundingClientRect().width;span.remove();return n;
   };
   return {loaded:document.fonts.size,right:Math.max(...tops),code:['Code','CodeBold'].flatMap(n=>['iiii','WWWW','1111','8888','한글','東京','=>=='].map(t=>ink(n,t))),
      eng:['DailyRegular','FormalRegular'].map(n=>ink(n,'Will it fit? A million little things.'))};
  },content);
  console.log(file,info);
  assert.equal(info.loaded,Object.keys(fonts).length);
  assert(Math.abs(info.eng[0]-info.eng[1])<.02);
  assert(info.right<=934);
  assert(info.code.every(n=>Math.abs(n-40)<.02));
  await page.locator('main').screenshot({path:renderDir+'/'+file+'.png'});
 }
 if(process.argv.includes('--installed')){
  const aliases=Object.entries(fonts).filter(([,path])=>path.startsWith(out+'/Static/'))
    .map(([alias,path])=>[alias,path.split('/').pop().slice(0,-4)]);
  assert.equal(aliases.length,8);
  const counts=await page.evaluate(async aliases=>{
   const c=document.createElement('canvas'); c.width=1300; c.height=100;
   const ctx=c.getContext('2d',{willReadFrequently:true}); ctx.scale(2,2);
   const ink={};
   for(const [alias,ps] of aliases){
    const installed='installed'+alias;
    document.fonts.add(await new FontFace(installed,'local("'+ps+'")').load());
    for(const text of ['Will it fit? 1111 vs 8888','오늘 오후 3시, 서울역에서 만나요.','if (x !== 0 && i >= 1) return true;']){
     const results=[];
     for(const family of [alias,installed]){
      ctx.clearRect(0,0,650,50);
      ctx.font='14px "'+family+'"'; ctx.fillText(text,10,28);
      const bytes=ctx.getImageData(0,0,c.width,c.height).data;
      let area=0;
      for(let i=3;i<bytes.length;i+=4)area+=bytes[i];
      results.push([ctx.measureText(text).width,area]);
     }
     if(results[0][1]<=0 || results[0][1]!==results[1][1] || Math.abs(results[0][0]-results[1][0])>.02)
      throw Error(ps+' does not match the release at 14 px '+JSON.stringify(results));
     (ink[alias]??=[]).push(results[1][1]);
    }
   }
   return ink;
  },aliases);
  for(const s of ['Daily','Formal']) for(let n=0;n<3;n++){
   assert(counts[s+'Thin'][n]<counts[s+'Regular'][n] && counts[s+'Regular'][n]<counts[s+'Bold'][n]);
  }
  for(let n=0;n<3;n++) assert(counts.Code[n]<counts.CodeBold[n]);
  console.log('Installed faces match all eight static files at 14 px.');
 }
 }finally{await b.close()}
})().catch(err=>{console.error(String(err.stack).slice(0,600));process.exitCode=1});
