const $=id=>document.getElementById(id),{docs,books,data,images}=db
const safe=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const paths={pause:'M8 5v14M16 5v14',play:'M7 4l13 8-13 8z',sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1',moon:'M20 15A9 9 0 0 1 9 3a9 9 0 1 0 11 12Z',next:'M4 12h16m-6-6 6 6-6 6',down:'M6 9l6 6 6-6',search:'M17 17l4 4M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0',star:'M6 3h12v18l-6-4-6 4z',close:'M6 6l12 12M6 18L18 6'}
const icon=(k,fill=false)=>'<svg width="17" height="17" viewBox="0 0 24 24" stroke="currentColor" fill="'+(fill?'currentColor':'none')+'" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" aria-hidden="true"><path d="'+paths[k]+'"/></svg>'
function load(k,f){try{return JSON.parse(localStorage.getItem('drive3-'+k))??f}catch{return f}}
function save(k,v){try{localStorage.setItem('drive3-'+k,JSON.stringify(v));return true}catch{return false}}
let dark=load('dark',false),paused=load('pause',false)||matchMedia('(prefers-reduced-motion: reduce)').matches,raf,last=0,t=1,mouse=0
const cv=$('flow'),ctx=cv.getContext('2d')
function paint(){
 const w=cv.width,h=cv.height
 ctx.clearRect(0,0,w,h)
 const colors=dark?['#0fb9e0','#3563fd','#9276ff','#59ccc8']:['#46c8ec','#477ef6','#9b7ee5','#34b7c6']
 for(let j=0;j<3;j++){
  let grad=ctx.createLinearGradient(0,0,w,0)
  ;[0,.22,.5,.78,1].forEach((z,i)=>grad.addColorStop(z,colors[(i+j)%4]+['c0','80','20','87','c8'][i]))
  ctx.strokeStyle=grad
  for(let k=0;k<40;k++){
   let v=k/39
   ctx.beginPath()
   for(let n=0;n<=130;n++){
    const x=n/130,a=x*2-1,side=a*a
    let y=.73-.34*side+.05*j+.038*Math.sin(x*8+t+j)+v*.065+side*(.25*Math.sin(t*.51+x*5+v*1.65+j*1.37)+.13*Math.cos(x*11+t*.62+v*2+j)+mouse*.07)
    ctx.lineTo(x*w,y*h)
   }
   ctx.globalAlpha=(dark?.26:.21)*(.5+.5*Math.cos(v*5+j*.7))+.043
   ctx.lineWidth=h/410*(1.1+Math.sin(v*Math.PI));ctx.stroke()
  }
 }
 ctx.globalAlpha=1
}
function size(){let d=Math.min(1.5,devicePixelRatio||1);cv.width=Math.floor(cv.clientWidth*d);cv.height=Math.floor(cv.clientHeight*d);paint()}
function frame(ms){if(paused||document.hidden)return;if(ms-last>=38){t+=Math.min(ms-last,70)*.00057;last=ms;paint()}raf=requestAnimationFrame(frame)}
function animate(){cancelAnimationFrame(raf);if(!paused&&!document.hidden)raf=requestAnimationFrame(frame)}
function controls(){
 document.documentElement.classList.toggle('dark',dark)
 $('theme').innerHTML=icon(dark?'sun':'moon')+'<span>'+(dark?'浅色':'深色')+'</span>'
 $('motion').innerHTML=icon(paused?'play':'pause')+'<span>'+(paused?'播放动效':'暂停动效')+'</span>'
 $('motion').ariaLabel=paused?'播放动效':'暂停动效';$('theme').ariaLabel=dark?'浅色模式':'深色模式'
 paint()
}
function motion(){paused=!paused;save('pause',paused);controls();animate()}
function theme(){dark=!dark;save('dark',dark);controls()}
window.addEventListener('resize',size);window.addEventListener('pointermove',e=>{mouse=e.clientX/window.innerWidth-.5});document.addEventListener('visibilitychange',animate)
let fav=load('fav',[]),historyList=load('recent',[]),m='',term='',page=0,section=0,found=[],timer
function toast(s){clearTimeout(timer);$('toast').textContent=s;$('toast').className='show';timer=setTimeout(()=>$('toast').className='',2400)}
const models=['FR-E800','FR-D800','MD630','V1000'],kind=['功能篇','维护篇','维护篇','参数手册','使用手册']
const maker=b=>books[b].name.split('_')[0],label=b=>books[b].model+' · '+kind[b]
function renderScreen(n,html){
 activeRequest++
 section=n;document.querySelectorAll('nav button').forEach((el,i)=>el.className=i===n?'active':'')
 $('main').innerHTML=html+'<footer><span>本机手册库　/　5 份手册 · 6,581 个段落</span><button onclick="help()">使用说明　↗</button></footer>'
 $('main').getAnimations?.().forEach(a=>{a.cancel();a.play()});window.scrollTo(0,0)
}
function form(compact=false){return `<form class="${compact?'compact':''}" onsubmit="event.preventDefault();requestQuery()"><div class="bar"><div class="select"><select aria-label="限定设备型号" id="model" onchange="syncModel()">${['',...models].map(x=>'<option '+(m===x?'selected':'')+' value="'+x+'">'+(x||'全部型号')+'</option>').join('')}</select>${icon('down')}</div><input type="search" id="q" oninput="suggest()" value="${safe(term)}" aria-label="查找手册原文" placeholder="试试“V1000 过载报警”或 fd07" autocomplete="off"><button class="primary">${icon('search')}智能检索</button><button type="button" class="action exact" onclick="exactSearch()">查找原文</button></div><div class="hints row" id="hint" aria-live="polite"></div></form>`}
function home(){
 m='';term='';page=0
 renderScreen(0,`<section class="hero"><h1>查找变频器手册</h1><p>输入问题检索相关段落，或按编号直接查原文。</p>${form()}<div class="row examples"><small>试试</small>${[['FR-E800','E.EHR'],['MD630','Fd-07'],['FR-D800','电机失步'],['V1000','Err16']].map(([b,w])=>`<button title="在 ${b} 中查找 ${w}" onclick="smart('${b}','${w}')">${w}</button>`).join('')}</div>
 ${historyList.length?'<div class="row examples"><small>最近查找</small>'+historyList.map((e,i)=>'<button onclick="recent('+i+')">'+safe(e[1].slice(0,16))+'</button>').join('')+'<button class="link" onclick="clearRecent()">清除记录</button></div>':''}</section>
 <section class="shelf"><div class="between"><h2>浏览手册</h2><small>选择手册，按页码或关键词查找</small></div>
 <div class="books">${[2,3,1,0,4].map(b=>`<button class="book" onclick="book(${b})" title="查看 ${label(b)}"><div class="stage"><div class="cover"><img src="${books[b].cover}" alt="${label(b)} 首页"></div></div><div class="between"><b>${books[b].model}</b><span class="open">打开${icon('next')}</span></div><small>${maker(b)} · ${kind[b]} · ${books[b].pages} 页</small></button>`).join('')}</div></section>`)
}
function recent(i){let [b,w,k]=historyList[i];return k==='H'?smart(b,w):lookup(b,w)}
function clearRecent(){historyList=[];save('recent',[]);home()}
function syncModel(){m=$('model').value;suggest()}

const norm=s=>s.normalize('NFKC').toUpperCase().replace(/\s+/g,'')
const index=docs.map(d=>norm(d[4]))
// 只使用手册里实际出现的参数编号。十六进制地址不提供参数别名。
const codeMap=new Map(),codeDocs=new Map()
for(const [i,d] of docs.entries()){
 for(const [code] of d[4].matchAll(/(?<![A-Za-z0-9])[A-Za-z][A-Za-z0-9]-[0-9]{2}(?![A-Za-z0-9])/g)){
  const id=norm(code)
  if(!codeDocs.has(id)){codeMap.set(id.replace('-',''),code);codeDocs.set(id,new Set())}
  codeDocs.get(id).add(i)
 }
}
// 以完整手册编号建别名索引。只在查询侧容忍插入符号，原文保持不变。
const aliases=new Map()
const tight=s=>s.normalize('NFKC').toUpperCase().replace(/[\s\p{P}~～+=|^$<>]/gu,'')
function alias(code){
 const k=tight(code),id=norm(code)
 if(!aliases.has(k))aliases.set(k,new Map())
 aliases.get(k).set(id,code)
}
for(const c of codeMap.values())alias(c)
for(const [i,d] of docs.entries()){
 for(const [code] of d[4].matchAll(/(?<![a-z0-9])(?:Err\d{2,3}(?:\.\d+)?|E\.\w{2,5}|E\d{3}\.\d+)(?![a-z0-9]|\.\d)/gi)){
  const id=norm(code)
  if(!codeDocs.has(id))codeDocs.set(id,new Set())
  codeDocs.get(id).add(i);alias(code)
 }
}
function parseCode(w){
 let s=w.normalize('NFKC').trim()
 const model=models.find(x=>s.toUpperCase().startsWith(x))
 if(model)s=s.slice(model.length)
 s=s.replace(/^[\s,。:：?！!]+/u,'').replace(/^(?:请问|帮我查一下|帮我查|查一下|面板显示|报警代码是|报错|报|出现|故障码|报警码|显示|这个|是|\s|[:,])+/u,'')
 s=s.replace(/(?:是什么故障|是什么问题|是什么意思|是啥意思|什么含义|什么意思|怎么理解|是什么|怎么处理|怎么办|怎么解决|故障|报警|呢|啊|吗|[?。!，,\s])+$/u,'')
 if(!/^[a-zA-Z0-9\s\p{P}~+=|^$<>]+$/u.test(s)||/[\/、;]|\d\s*[-~]\s*\d/.test(s))return {model,key:''}
 return {model,key:tight(s)}
}
function choices(w,model='',b=-1){
 const parsed=parseCode(w),k=parsed.key
 if(k.length<2||parsed.model&&model&&model!==parsed.model)return []
 const scope=model||parsed.model
 const picks=[]
 for(const [key,codes] of aliases){
  if(!key.startsWith(k))continue
  for(const [id,code] of codes){
   const rows=[...codeDocs.get(id)].filter(i=>(b<0||docs[i][0]===b)&&(!scope||books[docs[i][0]].model===scope))
   if(rows.length)picks.push({code,rows,exact:key===k})
  }
 }
 return picks.sort((a,b)=>Number(b.exact)-Number(a.exact)||a.code.localeCompare(b.code))
}
function suggest(b=-1){
 const w=$(b<0?'q':'bk').value,model=b<0?$('model').value:books[b].model
 const box=$(b<0?'hint':'bookHint'),list=choices(w,model,b)
 box.innerHTML=''
 if(!list.length)return
 const exact=list.filter(x=>x.exact)
 const text=document.createElement('small')
 text.textContent=exact.length===1?'识别为':'选择手册编号'
 box.append(text)
 for(const x of (exact.length?exact:list.slice(0,6))){
  const btn=document.createElement('button')
  btn.type='button';btn.className='mini'
  const [f,p,,,t]=docs[x.rows[0]]
  const title=t.split('|')[0].trim()
  const name=/^Err\d\d$/i.test(x.code)&&title.length<16&&t.split('|')[1]?.trim().startsWith(x.code)?' · '+title:''
  btn.textContent='定位原文 · '+x.code+name+'　'+(x.rows.length===1?books[f].model+' 第'+p+'页':x.rows.length+' 段')
  btn.onclick=()=>b<0?lookup(model||parseCode(w).model||'',x.code):bookSearch(b,x.code)
  box.append(btn)
 }
}
function canonical(w,model='',b=-1){
 const exact=choices(w,model,b).filter(x=>x.exact)
 if(exact.length===1)return exact[0].code
 const x=w.normalize('NFKC').trim()
 const key=norm(x).replace(/^([A-Z][A-Z0-9])[-‐‑‒–—−](\d{2})$/,'$1$2')
 if(codeMap.has(key))return codeMap.get(key)
 return x.split(/\s+/).map(k=>codeMap.get(norm(k))||k).join(' ')
}
function findText(w,inScope){
 const keys=w.split(/\s+/).map(norm)
 return index.flatMap((s,i)=>inScope(i)&&keys.every(k=>codeDocs.has(k)?codeDocs.get(k).has(i):s.includes(k))?[i]:[])
}
function direct(ids,w){
 if(ids.length===1&&codeDocs.has(norm(w))){
  view(ids[0],w)
  return true
 }
 return false
}
function lookup(model,w){
 $('sheet').close();m=model;term=w.normalize('NFKC').trim();page=0
 let title=models.find(x=>term.toUpperCase().startsWith(x))
 if(title&&(!m||m===title)){m=title;term=term.slice(title.length).replace(/^[，,\s]+/,'')}
 if(!term){found=docs.flatMap((d,i)=>books[d[0]].model===m?[i]:[]);return results()}
 term=canonical(term,m)
 found=findText(term,i=>!m||m===books[docs[i][0]].model)
 historyList=[[m,term],...historyList.filter(x=>x[0]!==m||x[1]!==term)].slice(0,3);save('recent',historyList)
 results();if(!direct(found,term))suggest()
}
function highlight(s,w){
 if(!w)return safe(s)
 let chunks=w.split(/\s+/).filter(Boolean).map(k=>k.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'))
 if(!chunks.length)return safe(s)
 return s.split(new RegExp('('+chunks.join('|')+')','ig')).map((x,i)=>i%2?'<mark>'+safe(x)+'</mark>':safe(x)).join('')
}
function meta(i){let [b,p,n,k]=docs[i];return '<div class="meta"><b>'+label(b)+'</b>PDF 第 '+p+' 页　印刷页 '+safe(n||'未确认')+'　段 '+safe(k)+'</div>'}
function star(i){return '<button class="action" data-idx="'+i+'" onclick="toggle('+i+')">'+icon('star',fav.includes(i))+(fav.includes(i)?'取消收藏':'收藏段落')+'</button>'}
function toggle(i){
 fav=fav.includes(i)?fav.filter(j=>j!==i):[i,...fav]
 if(!save('fav',fav))toast('浏览器限制存储，收藏仅在本次打开时有效')
 document.querySelectorAll('[data-idx="'+i+'"]').forEach(el=>el.outerHTML=star(i))
 if(section===2)favorites()
}
function item(i,w=''){
 const s=docs[i][4],k=w?s.toUpperCase().indexOf(w.toUpperCase().split(/\s+/)[0]):0,start=Math.max(0,k-60)
 return `<article class="result">${meta(i)}<p>${start?'…':''}${highlight(s.slice(start,start+205),w)}${s.length>start+205?'…':''}</p><div class="between"><button class="link" data-query="${safe(w)}" onclick="view(${i},this.dataset.query)">阅读本页上下文 ${icon('next')}</button>${star(i)}</div></article>`
}
function results(){
 renderScreen(0,`${form(true)}<div class="between"><h2>找到 ${found.length} 个段落</h2><button class="link" onclick="home()">重新选择手册</button></div><p class="muted">按原文顺序列出 · 空格可组合多个关键词</p>
 <div class="results">${found.length?found.slice(page*8,page*8+8).map(i=>item(i,term)).join(''):'<div class="empty">没有匹配的原文。试试只输入故障码，或删去部分关键词。<button class="action" onclick="home()">返回手册库</button></div>'}</div>
 ${found.length>8?'<div class="row pages"><button class="action" '+(!page?'disabled':'')+' onclick="page--;results()">上一页</button>'+(page+1)+' / '+Math.ceil(found.length/8)+'<button class="action" '+((page+1)*8>=found.length?'disabled':'')+' onclick="page++;results()">下一页</button></div>':''}`)
}
function modal(title,body){
 $('reader').innerHTML=`<div class="head between"><h2>${safe(title)}</h2><button class="action" onclick="$('sheet').close()">关闭 ${icon('close')}</button></div><div class="content">${body}</div>`
 if(!$('sheet').open)$('sheet').showModal()
 $('sheet').scrollTop=0
}
function links(b,p=1){return `<div class="row"><a class="action" href="${safe(books[b].url)}#page=${p}" target="_blank" rel="noopener">打开完整 PDF ↗</a><a class="link" href="${safe(books[b].official)}#page=${p}" target="_blank" rel="noreferrer">厂家原件 ↗</a></div>`}
function book(b){
 const f=books[b]
 modal(label(b),`<div class="info"><img src="${f.cover}" alt="手册首页"><div><h3>${safe(f.name)}</h3><p class="muted">${f.pages} 页 · ${docs.filter(d=>d[0]===b).length} 个已收录段落</p>${links(b)}<form class="row" onsubmit="event.preventDefault();readPage(${b},Number($('pn').value))"><label for="pn">PDF 页码</label><input type="number" id="pn" min="1" max="${f.pages}" value="1" required><button class="primary">跳到该页</button></form></div></div>
 <h3>在这本手册中查找</h3><form class="row" style="margin:14px 0" onsubmit="event.preventDefault();bookSearch(${b},$('bk').value)"><input id="bk" oninput="suggest(${b})" placeholder="输入手册关键词" required><button class="action">查找段落</button></form><div class="hints row" id="bookHint" aria-live="polite"></div><div id="inside"></div>`)
}
function bookSearch(b,w){
 if(!w.trim())return
 w=canonical(w,books[b].model,b)
 const hit=findText(w,i=>docs[i][0]===b)
 if(direct(hit,w))return
 $('inside').innerHTML='<small>找到 '+hit.length+' 个段落</small>'+hit.map(i=>item(i,w.trim())).join('')
}
function view(i,w=section===0?term:''){readPage(docs[i][0],Number(docs[i][1]),i,w)}
function zoom(b,p){$('full').src=images[b+'-'+p];$('full').className='';$('image').showModal();$('image').scrollTop=0}
function readPage(b,p,id=-1,w=''){
 if(!Number.isInteger(p)||p<1||p>books[b].pages)return
 let ids=docs.flatMap((d,i)=>d[0]===b&&+d[1]===p?[i]:[])
 modal(label(b)+'　PDF 第 '+p+' 页',`<div class="between"><button class="link" onclick="book(${b})">← 手册详情</button>${links(b,p)}</div>
 ${images[b+'-'+p]?'<button style="margin-top:14px" class="action" onclick="zoom('+b+','+p+')">放大查看手册原页</button>':''}
 <p class="muted" style="margin-top:14px">以下按手册清洗段落展示。表格及页内排版请以 PDF 为准。</p>
 ${ids.length?ids.map(i=>`<article id="d${i}" class="read ${id===i?'selected':''}"><div class="between">${meta(i)}${star(i)}</div><p>${highlight(docs[i][4],w)}</p></article>`).join(''):'<div class="empty">本页未收录文字段落，请打开完整 PDF 查看。</div>'}
 <div class="row pages"><button class="action" ${p===1?'disabled':''} onclick="readPage(${b},${p-1})">上一页</button><small>${p} / ${books[b].pages}</small><button class="action" ${p===books[b].pages?'disabled':''} onclick="readPage(${b},${p+1})">下一页</button></div>`)
 if(id>=0)$('sheet').scrollTop=Math.max(0,$('d'+id).offsetTop-160)
}
function favorites(){renderScreen(2,`<div class="sub"><h1>我的收藏</h1><p>已收藏 ${fav.length} 个段落 · 仅保存在本机浏览器</p></div><div class="results">${fav.length?fav.map(i=>item(i)).join(''):'<div class="empty">在检索结果里点击「收藏段落」，下次就能从这里直接打开。<button class="primary" onclick="home()">去查找手册</button></div>'}</div>`)}
function cases(){
 renderScreen(1,`<div class="sub"><h1>问答案例</h1><p>查看历史提问、当时的回答和手册依据。此页不发起新请求。</p></div><div class="results">${data.map((d,j)=>`<article class="result"><div class="meta"><b>${d.m}</b> ${d.status} · ${d.sec<.01?(d.sec*1000).toFixed(1)+' 毫秒':d.sec.toFixed(2)+' 秒'}</div><div class="between"><p>${safe(d.q)}</p><button class="link" onclick="example(${j})">${d.rows.length?'查看回答与依据':'查看追问'} ${icon('next')}</button></div></article>`).join('')}</div>`)
}
function example(j){
 let d=data[j],terms=d.id==='U03'?['输入缺相','输出缺相']:['电机过载','变频器过载']
 let html=`<small>${safe(d.q)}</small><div class="lead">${safe(d.text).replace(/\[(\d+)\]/g,(_,n)=>'<button class="mini inline" onclick="document.getElementById(\'cite'+n+'\').scrollIntoView()">依据 '+n+'</button>')}</div>`
 if(!d.rows.length)html+='<p>选择补充信息，查找对应手册段落</p><div class="row">'+terms.map(t=>`<button class="action" onclick="lookup('${d.m}','${t}')">查${t}</button>`).join('')+'</div>'
 else html+='<small>编号按本题候选顺序排列，原文匹配不能代替语义核对。</small>'+d.rows.map((i,k)=>{
 const [b,p,,,text]=docs[i],quotes=d.quotes[k+1]
 return `<section id="cite${k+1}" class="read"><div class="between"><b>[${k+1}] ${quotes?'引用依据':'候选段落'}</b>${star(i)}</div>${meta(i)}<p>${safe(quotes?quotes.join('\n'):text)}</p><div class="row" style="margin-top:16px"><button class="action" onclick="zoom(${b},${p})">放大原页</button><button class="link" onclick="view(${i})">阅读本页上下文 →</button></div></section>`
 }).join('')
 modal(d.m+' · '+d.status,html)
}
function help(){modal('使用说明','<h3>两种检索有什么区别？</h3><p>智能检索在本机进行术语识别、双路检索与融合排序。型号不明确时请补充信息。查找原文按文字定位，联想按钮可直接打开编号所在段落。两种检索都免费。只有在终端启用付费模式并在页面核对证据、确认付费后才会请求生成。</p><br><h3>怎么找故障码？</h3><p>先选型号，再输入手册用语，如“电机失步”。也可以直接输入“FR-E800 E.EHR”。例如输入 err，。1，2 可识别为 Err12。参数编号可省略连字符，例如 fd07 对应 Fd-07。只有一个匹配段落时会自动打开。多个关键词用空格分隔，需同时出现在同一段落。此处按文字匹配，不会调用云端生成答案。</p><br><h3>怎么找原页？</h3><p>选择“阅读本页上下文”打开已收录段落，再点“打开完整 PDF”查看本机文件。若浏览器阻止本机链接，可选“厂家原件”联网打开。PDF 阅读器若未自动定位，请按 PDF 页码跳转。</p><br><h3>怎样保存？</h3><p>选择“收藏段落”。本机浏览器可能限制文件存储，清除浏览器数据或移动文件可能导致记录不可用。按 Esc 关闭当前窗口。</p>')}
for(const el of [$('sheet'),$('image')])el.addEventListener('click',e=>{if(e.target===el&&e.target.id==='sheet')el.close()})
let activeRequest=0,lastResult=null
function exactSearch(){
 const text=$('q').value.trim()
 if(!text)return $('q').focus()
 lookup($('model').value,text)
}
function requestQuery(){
 let input=$('q').value.trim()
 if(!input)return toast('请输入问题、参数或报警代码')
 return smart($('model').value,input)
}
function localPlan(model,text){
 const parsed=parseCode(text),scope=model||parsed.model||''
 const hits=choices(text,scope).filter(x=>x.exact)
 // 仅当完整编号的所有出处都属于同一型号时自动限定型号。
 if(hits.length===1){
  const options=[...new Set(hits[0].rows.map(i=>books[docs[i][0]].model))]
  if(!scope&&options.length===1)model=options[0]
 }
 return {question:text,model}
}
async function smart(model,text){
 const req=localPlan(model,text)
 if(req.question.length>300)return toast('问题请控制在300字以内')
 m=req.model;term=text;lastResult=null
 renderScreen(0,form(true)+'<div class="empty" role="status">正在检索本机手册…</div>')
 const token=activeRequest
 try{
  const resp=await fetch('/search',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(req)})
  const r=await resp.json()
  if(token!==activeRequest)return
  if($('q').value!==text||$('model').value!==req.model){
   const pending=$('main').querySelector('[role=status]')
   if(pending)pending.textContent='问题或型号已更改，请重新提交。'
   return
  }
  if(!resp.ok)throw Error(r.error||'服务异常')
  for(const row of r.rows){
   const d=docs[row.index]
   if(!d||books[d[0]].name!==row.book||d[1]!==row.page||d[3]!==row.part||d[4]!==row.text)throw Error('手册版本不一致，请刷新页面')
  }
  historyList=[[m,text,'H'],...historyList.filter(x=>x[0]!==m||x[1]!==text)].slice(0,3);save('recent',historyList)
  lastResult=r;displayLocal(r)
 }catch(err){
  if(token!==activeRequest)return
  renderScreen(0,form(true)+'<div class="empty">本地服务连接失败或数据不一致，请检查启动窗口。<button class="action" onclick="exactSearch()">改用原文查找</button></div>')
 }
}
function displayLocal(r){
 const info=`<details class="read"><summary>查看检索过程</summary><p>原始输入　${safe(r.input)}<br>编号整理　${safe(r.normalized)}<br>规则处理　${safe(r.query)}<br>设备型号　${safe(r.model||'待确认')}<br>查询意图　${safe(r.intent||'待确认')}</p>${r.changes.map(x=>'<p>'+safe(x[0])+' → '+safe(x[1])+'</p>').join('')}<small>${r.ask?'路由阶段停止，未执行段落检索':'BM25 + BGE-M3 · RRF 融合 · 术语与意图加权 · 优先规则'}　后端 ${r.ms} ms</small></details>`
 let body=''
 if(r.ask){
  let tips=[]
  if(!r.model&&!models.some(x=>r.input.toUpperCase().includes(x)))tips=models
  else if(r.ask.includes('输入侧')&&r.input.includes('缺相'))tips=['输入侧','输出侧']
  else if(r.ask.includes('电机还是变频器')&&r.input.includes('过载'))tips=['电机','变频器']
  body=`<section class="read"><h2>请补充信息</h2><p>${safe(r.ask)}</p><div class="row" style="margin:16px 0">${tips.map(v=>'<button class="action" onclick="clarify(\''+v+'\')">'+v+'</button>').join('')}</div><small>也可以在上方输入框中修改原问题，再点“智能检索”。</small></section>`
 }else{
  body=`${answerPanel(r)}<div class="between"><h2>${safe(r.model)} · 检索证据</h2><button class="link" onclick="exactSearch()">切换到原文查找</button></div><p class="muted">按 H 方案排序的前 ${r.rows.length} 段原文。请结合手册核对。</p><div class="results">${r.rows.map((x,i)=>`<article class="result"><div class="between"><b>候选 ${i+1}</b>${meta(x.index)}</div><p style="white-space:pre-wrap">${highlight(x.text,r.query)}</p><div class="between"><button class="link" onclick="view(${x.index},lastResult.query)">阅读本页上下文 →</button>${star(x.index)}</div></article>`).join('')}</div>`
 }
 renderScreen(0,form(true)+body+info)
}
function clarify(value){
 const r=lastResult
 if(models.includes(value))return smart(value,r.input)
 const kw=value.endsWith('侧')?'缺相':'过载'
 const text=r.input.replace(kw,value+kw)
 return smart(r.model||m,text)
}

function answerPanel(r){
 if(!r.eligible?.length)return '<section class="read">未找到符合编号和型号要求的完整证据，仅展示候选原文。</section>'
 return `<section class="read" id="answerBox" aria-live="polite"><div class="between"><h2>依据手册回答</h2><span class="tag">${r.cloud?'逐次确认付费':'仅本地检索'}</span></div>
 <p>${r.cloud?'核对问题与证据后再决定是否发送。':'未启用付费生成。你可以核对问题和筛选后的证据。'}</p>
 <div class="row" style="margin-top:14px"><button class="${r.cloud?'primary':'action'}" onclick="previewAnswer()">${r.cloud?'预览并确认生成':'查看证据清单'} · ${r.eligible.length} 段</button></div></section>`
}
function unchanged(r){
 return r===lastResult&&$('q').value.trim()===r.input&&$('model').value===m
}
function previewAnswer(){
 const r=lastResult
 if(!unchanged(r))return toast('请先重新检索修改后的问题。')
 modal('问题与证据清单',`<p class="lead">${safe(r.question)}</p>
 <small>编号按筛选后的证据顺序排列。页面、文件名和段号仅用于本地核对。</small>
 ${r.eligible.map((idx,j)=>`<article class="read"><b>证据 [${j+1}] · 候选 ${r.rows.findIndex(x=>x.index===idx)+1}</b>${meta(idx)}<p>${safe(docs[idx][4])}</p></article>`).join('')}
 ${r.cloud?`<p>确认后会将以上问题和 ${r.eligible.length} 段原文发送给 DeepSeek（deepseek-flash），调用一次，按用量计费。请勿提交敏感信息。</p><div class="row" style="margin-top:14px"><button class="primary" onclick="sendAnswer(this)">确认付费生成一次</button><button class="action" onclick="$('sheet').close()">取消</button></div>`:'仅本地预览，未发送任何内容。'}`)
}
function showAnswer(r,out){
 if(out.status!=='ok')return '<h2>保留手册原文</h2><p>'+safe(out.message||'暂不能确认回答，请查看候选证据。')+'</p>'
 const text=safe(out.text).replace(/\[(\d+)\]/g,(_,n)=>'<button class="mini inline" onclick="openQuote('+Number(n)+')">依据 ['+Number(n)+']</button>')
 return `<div class="between"><h2>手册回答</h2><span class="tag">已核验引文字面</span></div><p class="lead">${text}</p><small>点击依据查看摘录与出处。语义仍需核对。生成与核验 ${Number(out.ms)} ms · 用量 ${Number.isInteger(out.tokens)?out.tokens:'未返回'} token</small>`
}
function openQuote(n){
 const r=lastResult,i=r.eligible[n-1],quotes=r.answer.quotes[n]
 if(!quotes||!r.eligible.includes(i))return
 modal('引用依据 ['+n+']',meta(i)+'<section class="read"><p>'+safe(quotes.join('\n'))+'</p></section><button class="action" onclick="view('+i+',lastResult.query)">阅读本页上下文 →</button>'+links(docs[i][0],docs[i][1]))
}
async function sendAnswer(btn){
 const r=lastResult
 if(!r?.cloud||!r.ticket||!unchanged(r))return
 const ticket=r.ticket,token=activeRequest
 delete r.ticket;btn.disabled=true;$('sheet').close()
 const box=$('answerBox')
 box.textContent='正在生成并核验引用，请勿重复提交。'
 try{
  const res=await fetch('/answer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ticket,confirmed:true})})
  const out=await res.json()
  if(token!==activeRequest||lastResult!==r)return
  r.answer=out;box.innerHTML=showAnswer(r,out)
 }catch{
  if(token===activeRequest)box.textContent='连接中断，请先核对用量，系统不会自动重发。'
 }
}

size();controls();animate();home()
