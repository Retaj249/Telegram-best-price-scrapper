const $=s=>document.querySelector(s), el=(tag,text)=>{const n=document.createElement(tag);n.textContent=text;return n}
const [launchToken,launchMode]=location.hash.slice(1).split('&')
const token=launchToken||sessionStorage.getItem('accuup-token')||sessionStorage.getItem('key')
sessionStorage.setItem('accuup-token',token)
history.replaceState(null,'','/')

let state={}, tab='All', ascending=true, timer, selected=[], previous, channelKey, seq=0
const fields=[
 ['origin','origin','Offer type'],['product','product','Product'],['availability','availability','Stock'],
 ['term','term','Duration'],['type','account','Account'],['currency','currency','Currency'],['coverage','coverage','Warranty']
]
const groups={All:'All offers',With:'With warranty',Without:'Without warranty',Review:'Review'}
const dialog=$('#connection')
const fmtDate=(stamp,full=false)=>new Date(stamp*1000).toLocaleString('en-US',{
  ...(full?{month:'short',day:'numeric',year:'numeric'}:{}),hour:'numeric',minute:'2-digit'
})
const fmtPrice=value=>'$'+value.toFixed(2)
const known=v=>v && v.toUpperCase()!=='UNSPECIFIED'
const icon=name=>{
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg')
 svg.setAttribute('class','icon')
 svg.setAttribute('aria-hidden','true')
 const use=document.createElementNS(svg.namespaceURI,'use')
 use.setAttribute('href','#i-'+name)
 svg.append(use)
 return svg
}
function show(panel){
 if(!panel.open)panel.showModal()
}
for(const panel of document.querySelectorAll('dialog')){
 const close=el('button','')
 close.className='iconBtn'
 close.setAttribute('aria-label','Close')
 close.append(icon('close'))
 close.onclick=()=>panel.close()
 panel.querySelector('.dialogHead').append(close)
 panel.onclick=e=>{
  if(e.target!==panel)return
  const box=panel.getBoundingClientRect()
  if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)panel.close()
 }
}
async function call(action='state',data={}){
 clearTimeout(timer)
 const id=++seq
 try{
  const res=await fetch('/'+action,{method:'POST',headers:{'X-Key':token,'Content-Type':'application/json'},body:JSON.stringify(data)})
  if(!res.ok)throw Error()
  const next=await res.json()
  if(id!==seq)return
  state=next
  render()
  if(state.busy)timer=setTimeout(()=>call(),state.action==='web-open'?1000:500)
  else if(state.stage==='ready'&&state.transport==='web')timer=setTimeout(async function watch(){
   try{
    const info=await fetch('/activity',{method:'POST',headers:{'X-Key':token}})
    if(!info.ok)return
    if(id!==seq)return
    const activity=await info.json()
    if(id!==seq)return
    if(activity.revision!==state.revision)call()
    else timer=setTimeout(watch,3000)
   }catch{}
  },3000)
 }catch(e){$('#error').textContent='Connection lost. Reopen AccuUp Price Finder.'}
}

function sourceLabel(title){
 return title.replace(/^(Digital · )?(Verify store bot|Channel\/group|Channel|Bot|Group) · /,'')
}
function count(){
 const total=Object.keys(state.channels).length
 const sample=$('#mode').value==='sample'
 $('#count span').textContent=sample?'Sample ads':selected.length?selected.length+' of '+total+(total===1?' source':' sources'):'Select sources'
 $('#count').classList.toggle('choose',!sample&&!selected.length)
 $('#selection').textContent=sample?'':selected.length+' of '+total+' selected'
 const visible=[...document.querySelectorAll('#channels label:not([hidden]) input')]
 $('#selectAll').disabled=!visible.some(b=>!b.checked)
 $('#selectAll').textContent=$('#findSource').value.trim()?'Select matches':'Select all'
 $('#clear').disabled=!selected.length
 $('#noSources').hidden=!!visible.length
}
function filterSources(){
 const term=$('#findSource').value.trim().toLowerCase()
 for(const row of $('#channels').children)row.hidden=!row.textContent.toLowerCase().includes(term)
 count()
}
function renderSources(s,ready,web){
 const sample=$('#mode').value==='sample'
 $('#liveSources').hidden=sample||!ready
 $('#deepBox').hidden=sample||!ready||!web
 $('#count').disabled=s.busy
 $('#mode').disabled=s.busy
 $('#refresh').disabled=s.busy
 $('#refresh').classList.toggle('loading',s.action==='refresh')
 $('#sourceHint').textContent=web?'Only authorized sources and verified bots. Exclude personal chats. Opening a chat can mark it read.':'Choose only authorized channels and bots.'
 $('#botOptions').hidden=$('#deepBox').hidden||!['browse','keyboard'].includes($('#deep').value)
 const signature=JSON.stringify([s.transport,s.channels,s.selected])
 if(channelKey!==signature){
  const keep=channelKey&&s.action!=='search'&&s.stage==='ready'&&previous===s.stage
  selected=keep?selected.filter(k=>k in s.channels):s.selected.slice()
  channelKey=signature
  $('#channels').replaceChildren()
  for(const [id,title] of Object.entries(s.channels)){
   const label=el('label',''),box=el('input',''),name=el('span',sourceLabel(title))
   const possibleBot=web&&/^\d+$/.test(id)
   const kind=web?(possibleBot?'Verify bot':'Channel / group'):title.replace(/^Digital · /,'').split(' · ')[0]
   box.type='checkbox'
   box.value=id
   box.checked=selected.includes(id)
   box.onchange=()=>{
    selected=box.checked?[...selected,id]:selected.filter(k=>k!==id)
    count()
   }
   name.dir='auto'
   label.append(box,name,el('small',kind))
   $('#channels').append(label)
  }
 }
 filterSources()
}
function openSources(){
 $('#findSource').value=''
 filterSources()
 show($('#sources'))
 if(!$('#liveSources').hidden)$('#findSource').focus()
}
$('#count').onclick=openSources
$('#findSource').oninput=filterSources
$('#doneSources').onclick=()=>$('#sources').close()
$('#refresh').onclick=()=>call('refresh')
$('#selectAll').onclick=()=>{
 const ids=new Set(selected)
 for(const input of document.querySelectorAll('#channels label:not([hidden]) input')){
  ids.add(input.value)
  input.checked=true
 }
 selected=[...ids]
 count()
}
$('#clear').onclick=()=>{
 selected=[]
 document.querySelectorAll('#channels input').forEach(b=>b.checked=false)
 count()
}
$('#mode').onchange=()=>{
 $('#startBots').checked=false
 if($('#mode').value==='live'&&state.stage!=='ready'){
  $('#mode').value='sample'
  $('#sources').close()
  show(dialog)
 }
 render()
}
function updateLogin(s,ready,web){
 $('#display').hidden=!s.desktop||!web
 $('label[for=proxyPort]').textContent=s.proxyHost||'127.0.0.1'
 $('#webBox').hidden=!web&&s.stage!=='setup'
 $('#webHint').textContent=ready?'Closing keeps your session. Sign out in Telegram to revoke access.':web?s.status:'Scan the QR code in Edge from Telegram → Settings → Devices. Keep Clash running.'
 if(s.desktop&&!ready)$('#webHint').textContent=web?s.status:'Scan the QR code in the browser tab from Telegram → Settings → Devices. Keep Clash running.'
 $('#openWeb').hidden=ready||s.action==='web-open'
 $('#openWeb').disabled=s.busy
 $('#closeWeb').hidden=!web
 $('#closeWeb').disabled=s.busy&&s.action!=='web-open'
 $('#closeWeb').textContent=s.action==='web-open'?'Cancel connection':'Close Telegram Web'
 if(!previous||s.proxyStatus)$('#proxyPort').value=s.proxyPort
 $('#proxyPort').disabled=s.busy||s.stage!=='setup'
 $('#probe').disabled=s.busy
 $('#probe').textContent=s.action==='proxy-test'?'Testing…':'Test & save'
 $('#proxyResult').textContent=s.action==='proxy-test'?'Checking Telegram…':s.proxyStatus||'Test the port before signing in.'
 $('#account').classList.toggle('online',ready)
 $('#account span').textContent=ready?(web?'Telegram Web':'Telegram'):'Connect Telegram'
 $('#account').title=ready?'Connected · Manage Telegram':'Connect Telegram'
 $('#login').hidden=web
 $('#setup').hidden=s.stage!=='setup'
 $('#verify').hidden=!['password','code'].includes(s.stage)
 $('#retry').hidden=$('#verify').hidden
 $('#retry').disabled=s.busy
 $('#verify span').textContent=s.stage==='code'?'Telegram sign-in code':'Two-step password'
 $('#value').type=s.stage==='code'?'text':'password'
 $('#connected').hidden=!ready||web
 $('#submit').textContent=s.busy?'Please wait…':({setup:'Send code',code:'Verify code',password:'Sign in',ready:'Disconnect'})[s.stage]||''
 $('#submit').disabled=s.busy
 $('#message').textContent=s.error
 $('#configured').textContent=s.luna?'Connected':'Set up'
 $('#forget').hidden=!s.luna
}
function fact(list,label,value){
 if(value==null||value==='')return
 const dd=el('dd',value)
 dd.dir='auto'
 list.append(el('dt',label),dd)
}
function renderReport(s){
 const busy=s.action==='search'
 const partial=s.skipped||s.partial?.length||/partial results|remaining offers/i.test(s.status)
 const indicator=$('#reports')
 indicator.hidden=!s.mode&&!s.busy&&!partial
 indicator.classList.toggle('partial',!!partial&&!s.busy)
 indicator.classList.toggle('running',s.busy)
 $('#reports use').setAttribute('href','#i-'+(s.busy?'report':partial?'unknown':'done'))
 const ai=busy&&s.status.startsWith('JEV')
 const shortStatus=ai?s.status:busy&&s.status.startsWith('Asking Luna')?'Expanding search…':busy?'Searching '+s.progress+'/'+s.total:
  s.busy?s.status:partial?'Partial results':s.status.startsWith('Search complete')?'Search complete':'Search details'
 $('#status').textContent=shortStatus
 $('progress').hidden=!busy
 const fraction=ai&&s.status.match(/(\d+)\/(\d+)/)
 $('progress').max=fraction?Number(fraction[2]):s.total||1
 $('progress').value=fraction?Number(fraction[1]):s.progress
 const list=$('#stats')
 list.replaceChildren()
 fact(list,'Status',s.status)
 if(s.mode){
  fact(list,'Search',s.query+' · '+s.hours+'h')
  fact(list,s.mode==='Sample'?'Sample ads':'Sources',s.progress+' / '+s.total+(s.skipped?' · '+s.skipped+' skipped':''))
  fact(list,'Offers',s.rows.length+' unique · '+s.duplicates+' duplicates')
  fact(list,'Aliases',s.expansion)
  fact(list,'Rates',s.fx)
 }
 $('#issues').replaceChildren(...(s.partial||[]).map(t=>el('p',t)))
 $('#stores').hidden=!s.menus?.length
 $('#menuReports').replaceChildren(...(s.menus||[]).map(m=>{
  const row=el('article','')
  row.append(el('strong',m.name),el('p',m.status))
  if(m.related)row.append(el('small','Separate API category · '+m.related))
  const detail=[m.pages+' pages',m.actions+' actions',(m.offers??0)+' offers']
  if(m.guided)detail.push('JEV × '+m.guided)
  if(m.reused)detail.push('Learned route × '+m.reused)
  if(m.limit)detail.push('AI limit reached')
  if(m.fallback)detail.push('Local fallback')
  row.append(el('small',detail.join(' · ')))
  const route=[m.started?'/start':'',...(m.route||[])].filter(Boolean)
  if(route.length)row.append(el('small',route.join(' → ')))
  return row
 }))
}
$('#reports').onclick=()=>show($('#report'))
let lastSearch
function render(){
 const s=state,ready=s.stage==='ready',web=s.transport==='web'
 const searching=s.action==='search'
 updateLogin(s,ready,web)
 if(previous!==s.stage){
  if(ready){$('#mode').value='live';dialog.close()}
  if(previous==='ready'&&!ready){$('#mode').value='sample';dialog.close()}
  $('#value').value=''
 }
 const search=JSON.stringify([s.query,s.hours])
 if(lastSearch!==search&&s.query&&s.hours){
  lastSearch=search
  $('#query').value=s.query
  if(Number($('#unit').value)*Number($('#span').value)!==s.hours){
   $('#unit').value='1'
   $('#span').max=8760
   $('#span').value=s.hours
  }
  updateUnits()
 }
 renderSources(s,ready,web)
 previous=s.stage
 $('#error').textContent=s.error||''
 for(const id of ['query','unit','span','deep','startBots'])$('#'+id).disabled=s.busy
 $('#go').disabled=s.busy&&!searching
 $('#go span').textContent=searching?'Stop':'Start Search'
 $('#go use').setAttribute('href',searching?'#i-stop':'#i-arrow')
 $('#go').classList.toggle('stop',searching)
 renderReport(s)
 $('footer').hidden=!s.mode
 $('footer a').title=s.fx
 for(const [id,key] of fields){
  const box=$('#'+id),old=box.value
  const values=new Set(s.rows.map(r=>r[key]).filter(Boolean))
  if(old&&s.busy)values.add(old)
  const opts=['',...values]
  if(JSON.stringify(opts)===box.dataset.values)continue
  box.dataset.values=JSON.stringify(opts)
  box.replaceChildren(...opts.map(v=>new Option(v||(id==='availability'?'Exclude sold out':'Any'),v)))
  box.value=values.has(old)?old:''
 }
 results()
}
let opening=''
function openDisplay(){
 if(!state.desktop)return
 const viewer=window.open('/desktop','accuupDisplay')
 if(viewer)viewer.focus()
 else $('#error').textContent='Allow popups, then choose Telegram → View browser.'
}
async function openOffer(row){
 if(opening)return
 openDisplay()
 opening=row.uid
 $('#openNotice').hidden=false
 $('#openNotice').textContent='Opening in Telegram Web via Clash…'
 clearTimeout(openOffer.timer)
 results()
 try{
  const response=await fetch('/open-offer',{method:'POST',headers:{'X-Key':token,'Content-Type':'application/json'},body:JSON.stringify({uid:row.uid}),signal:AbortSignal.timeout(40000)})
  const result=await response.json()
  if(!response.ok||!result.ok)throw Error(result.error||'Unable to open Telegram Web.')
  $('#openNotice').textContent=row.bot?'Bot chat opened in Telegram Web':'Message opened in Telegram Web'
 }catch(e){
  $('#openNotice').textContent=e.message||'Connection lost. Check Clash and try again.'
 }finally{
  opening=''
  results()
  clearTimeout(openOffer.timer)
  openOffer.timer=setTimeout(()=>{if(!opening)$('#openNotice').hidden=true},8500)
 }
}

function labelPrice(r){
 if(r.uncertain)return 'Verify price'
 const amount=r.usd!=null?fmtPrice(r.usd):r.amount.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:5})+(known(r.currency)?' '+r.currency:'')
 return (r.from_price?'From ':'')+amount
}
function sourcePrice(r){
 if(r.uncertain)return 'See details'
 if(!known(r.currency))return 'Currency unknown'
 if(r.usd==null)return 'No USD rate'
 if(r.currency!=='USD')return r.amount+' '+r.currency
 if(r.monthly!=null&&r.monthly!==r.usd)return fmtPrice(r.monthly)+' / mo'
 return ''
}
const names={chatgpt:'ChatGPT',gpt:'GPT',netflix:'Netflix',capcut:'CapCut',canva:'Canva',
  youtube:'YouTube',spotify:'Spotify',snapchat:'Snapchat',api:'API',cdk:'CDK',upi:'UPI',
  gopay:'GoPay',googlepay:'Google Pay',visa:'Visa',pixpay:'PixPay',xp:'XP',ai:'AI',pro:'Pro',
  plus:'Plus',premium:'Premium',family:'Family',shared:'Shared',private:'Private',business:'Business'}
function offerName(r){
 let title=r.excerpt.replace(/^(\W*product\s*:\s*)/i,'').replace(/\b(?:full warranty|no warranty|without warranty|fw|nw)\b/gi,'')
 if(!r.uncertain&&r.price_text)title=title.replace(r.price_text,'')
 title=title.replace(/(?:\bsave|\bdiscount|خصم|скидка)\s*[:\-]?\s*[$€₽£]?\s*[\d.,]+\s*(?:usd|eur|rub|[$€₽£%])?/gi,'')
 if(!r.uncertain&&r.product==='Service'){
  title=title.replace(/(?:[$€₽£]\s*[\d.,]+|[\d.,]+\s*(?:usd[t]?|eur|rub|[$€₽£]))\s*(?:→|->|➡)?/gi,'')
             .replace(/\b(?:old price|price|now|was|gia)\s*[:\-]?\s*$/i,'')
 }
 if(r.stock!=null)title=title.replace(/\b\d+\s+stock\b/i,'')
 if(r.availability==='Sold out')title=title.replace(/نفدت الكم[ية]*|sold out|out of stock/gi,'')
 title=title.replace(/\bprice\s*$/i,'').replace(/\b(?:[0-9]+\s*(?:months?|years?|days?|m(?!\s*(?:tokens?|credits?|requests?|calls?)\b)|y|d)|monthly|yearly)\b/ig,m=>known(r.term)?'':m)
   .replace(/\(\s*\)|\[\s*\]/g,'').replace(/[|·•—┊]+/g,' ').replace(/\s+/g,' ').replace(/^[\s\-–:]+|[\s\-–:,/]+$/g,'')
   .replace(/\b[a-z]+\b/g,m=>names[m]||m)
 return title.length>1?title[0].toUpperCase()+title.slice(1):r.excerpt
}
function offerDetail(r){
 const list=$('#facts')
 list.replaceChildren()
 $('#offerInfo').replaceChildren(el('strong',r.channel),el('p',r.excerpt))
 $('#offerInfo p').dir='auto'
 fact(list,'Price',labelPrice(r)+(!r.uncertain&&!known(r.currency)?' · currency unknown':''))
 if(!r.uncertain){
  if(r.usd!=null&&r.currency!=='USD')fact(list,'Listed',r.amount+' '+r.currency)
  if(r.monthly!=null&&r.monthly!==r.usd)fact(list,'Monthly',fmtPrice(r.monthly))
 }
 if(known(r.term))fact(list,'Duration',r.term)
 if(known(r.account))fact(list,'Account',r.account)
 fact(list,'Warranty',r.coverage==='Warranty'?r.warranty:r.coverage)
 for(const [key,value] of Object.entries(r.attributes||{}))fact(list,key,value)
 fact(list,'Stock',r.stock>0?r.stock+' in stock':r.availability)
 if(r.stockTime)fact(list,'Bot update',fmtDate(r.stockTime,true))
 if(r.product!=='Service')fact(list,'Product',r.product)
 fact(list,'Source',r.origin+' · '+fmtDate(r.stamp,true))
 fact(list,'Menu',r.route?.join(' → '))
 if(r.analysisSource)fact(list,'Analysis',r.analysisSource)
 const d=r.decision
 $('#analysis').hidden=!d
 $('#analysis').open=false
 if(d){
  const scores=$('#scores')
  scores.replaceChildren()
  for(const [key,value] of Object.entries(d.labels))fact(scores,key,value+' · '+d.scores[key]+'%')
  $('#notes').textContent=d.notes.join(' · ')
 }
 $('#offer .dialogFoot').hidden=!r.link
 $('#openOriginal').disabled=!!opening
 $('#openOriginal').onclick=()=>{$('#offer').close();openOffer(r)}
 show($('#offer'))
}
function makeSource(r){
 const badge=el('span','')
 const words=r.channel.replace(/['’]s\b/gi,'').match(/[\p{L}\p{N}]+/gu)||[]
 badge.textContent=words.slice(0,2).map(w=>Array.from(w)[0]).join('').toUpperCase()||'#'
 let hash=0
 for(const char of r.channel)hash=(hash*31+char.codePointAt(0))>>>0
 badge.className='avatar tone'+(hash%6)
 badge.setAttribute('aria-hidden','true')
 const text=el('div','')
 const name=el('div',r.channel)
 name.dir='auto'
 const day=new Date(r.stamp*1000)
 const when=day.toDateString()===new Date().toDateString()?fmtDate(r.stamp):day.toLocaleDateString('en-US',{month:'short',day:'numeric'})
 const sub=el('small',(r.link?r.origin:'Sample')+' · '+when)
 sub.title=fmtDate(r.stamp,true)
 text.append(name,sub)
 const wrap=el('div','')
 wrap.className='sourceInfo'
 wrap.append(badge,text)
 return wrap
}
function offerRow(r){
 const tr=document.createElement('tr')
 const cell=name=>{const td=tr.insertCell();td.className=name;return td}
 const amount=cell('amount')
 const price=el('strong',labelPrice(r))
 if(r.uncertain||!known(r.currency))price.className='unknown'
 amount.append(price)
 const listed=sourcePrice(r)
 if(listed)amount.append(el('small',listed))
 const item=cell('item')
 const name=el('button',offerName(r))
 name.className='offerName'
 name.dir='auto'
 name.title=r.excerpt
 name.setAttribute('aria-haspopup','dialog')
 item.append(name)
 const details=[]
 if(r.product==='API / credits'&&!/\bapi\b/i.test(name.textContent))details.push('API / credits')
 if(known(r.account)&&!name.textContent.toLowerCase().includes(r.account.toLowerCase()))details.push(r.account)
 if(r.availability==='Sold out')tr.className='sold'
 if(r.stock>0)details.push(r.stock+' in stock')
 else if(r.origin==='Catalog'&&r.availability!=='Sold out')details.push(r.availability==='In stock'?'In stock':r.availability==='Stale'?'Stock outdated':'Stock unverified')
 if(details.length)item.append(el('small',details.join(' · ')))
 const term=cell('term')
 term.textContent=known(r.term)?r.term:'—'
 if(!known(r.term))term.classList.add('unspecified')
 const warranty=cell('warranty')
 const badge=el('span','')
 badge.className='badge '+r.group
 const coverage=r.group==='Review'?'Unclear':r.group==='Without'?'None':r.coverage==='Full warranty'?'Full':r.warranty.match(/\b\d+\s*(?:days?|hours?|months?|[dhm]|يوم|ايام|ساعة)\b/i)?.[0]||'Included'
 badge.append(icon(({With:'shield',Without:'none',Review:'unknown'})[r.group]),coverage)
 badge.title=r.warranty
 warranty.append(badge)
 if(r.availability==='Sold out')warranty.append(el('small','Sold out'))
 cell('source').append(makeSource(r))
 const actions=cell('actions')
 const wrap=el('div','')
 if(r.link){
  const open=el('button',opening===r.uid?'Opening…':'Open')
  open.className='offerLink'
  open.append(icon('open'))
  open.title=r.bot?'Open bot chat in Telegram':'Open message in Telegram'
  open.disabled=!!opening
  open.onclick=e=>{e.stopPropagation();openOffer(r)}
  wrap.append(open)
 }
 const detail=el('button','')
 detail.append(icon('more'))
 detail.className='iconBtn'
 detail.title='Offer details'
 detail.setAttribute('aria-label','Details for '+r.channel)
 wrap.append(detail)
 actions.append(wrap)
 tr.onclick=()=>{if(!getSelection()?.toString())offerDetail(r)}
 name.onclick=detail.onclick=e=>{e.stopPropagation();offerDetail(r)}
 return tr
}
for(const [key,title] of Object.entries(groups)){
 const button=el('button','')
 button.dataset.tab=key
 button.setAttribute('aria-label',title)
 const short=el('span',title.split(' ')[0])
 short.className='short'
 button.append(el('span',title),short,el('b','0'))
 button.onclick=()=>{tab=key;results()}
 $('#tabs').append(button)
}
function updateFilters(){
 const applied=$('#applied')
 applied.replaceChildren()
 for(const [id,,label] of [...fields,['max','','Max USD']]){
  const field=$('#'+id)
  if(!field.value)continue
  const chip=el('button',label+' · '+field.value)
  chip.setAttribute('aria-label','Remove '+label+' filter')
  chip.append(icon('close'))
  chip.onclick=()=>{field.value='';results();$('#filterBtn').focus()}
  applied.append(chip)
 }
 const n=applied.childElementCount
 applied.hidden=!n
 $('#filterBtn b').hidden=!n
 $('#filterBtn b').textContent=n
 if(n>1){
  const clear=el('button','Reset')
  clear.onclick=resetFilters
  clear.className='quiet'
  applied.append(clear)
 }
}
function resetFilters(){
 document.querySelectorAll('.filters select,.filters input').forEach(n=>n.value='')
 results()
}
$('#filterBtn').onclick=()=>show($('#filters'))
$('#resetFilters').onclick=resetFilters
$('#doneFilters').onclick=()=>$('#filters').close()
$('.filters').oninput=results
$('#sort').onclick=()=>{ascending=!ascending;results()}
function results(){
 if(!state.rows)return
 updateFilters()
 const max=$('#max').value
 const hiddenSold=$('#availability').value?0:state.rows.filter(r=>r.availability==='Sold out').length
 const count=state.rows.length-hiddenSold
 $('#summary').textContent=count+(count===1?' unique offer':' unique offers')+
  (hiddenSold?' · '+hiddenSold+' sold out hidden':'')+
  (state.duplicates?' · '+state.duplicates+(state.duplicates===1?' duplicate':' duplicates')+' removed':'')
 const rows=state.rows.filter(r=>(!hiddenSold||r.availability!=='Sold out')&&fields.every(([id,k])=>!$('#'+id).value||$('#'+id).value===r[k])&&
  (!max||(r.usd!=null&&r.usd<=Number(max))))
 const direction=ascending?1:-1
 rows.sort((a,b)=>Number(a.availability==='Sold out')-Number(b.availability==='Sold out')||
   Number(a.usd==null)-Number(b.usd==null)||Number(a.uncertain)-Number(b.uncertain)||
   (a.usd!=null?(a.usd-b.usd)*direction:a.currency.localeCompare(b.currency)||(a.amount-b.amount)*direction))
 $('th.amount').setAttribute('aria-sort',ascending?'ascending':'descending')
 const inTab=(r,key)=>key==='All'||r.group===key
 for(const button of $('#tabs').children){
  const key=button.dataset.tab
  button.querySelector('b').textContent=rows.filter(r=>inTab(r,key)).length
  button.setAttribute('aria-pressed',tab===key)
 }
 const visible=rows.filter(r=>inTab(r,tab))
 $('tbody').replaceChildren(...visible.map(offerRow))
 $('table').hidden=!visible.length
 $('#empty').hidden=!!visible.length
 const searching=state.action==='search'
 const filtered=!$('#applied').hidden&&!rows.length
 $('#empty p').textContent=searching?'Searching…':!state.mode?'Search for a service to see offers':filtered?'No offers match these filters':rows.length?'No offers in this category':'No offers found'
 const action=$('#emptyAction')
 action.hidden=searching||(!filtered&&!rows.length)
 action.textContent=filtered?'Clear filters':'Show all offers'
 action.onclick=filtered?resetFilters:()=>{tab='All';results()}
 $('#doneFilters').textContent=visible.length?'Show '+visible.length+(visible.length===1?' offer':' offers'):'Done'
}
$('#login').onsubmit=e=>{
 e.preventDefault()
 const action={setup:'send',ready:'logout'}[state.stage]||state.stage
 call(action,{port:Number($('#proxyPort').value),...Object.fromEntries(['api','hash','phone','value'].map(k=>[k,$('#'+k).value]))})
 $('#hash').value=$('#value').value=''
}
$('#account').onclick=()=>dialog.showModal()
$('#display').onclick=openDisplay
$('#openWeb').onclick=()=>{
 openDisplay()
 call('web-open',{port:Number($('#proxyPort').value)})
}
$('#closeWeb').onclick=()=>call(state.action==='web-open'?'stop':'web-close')
$('#probe').onclick=()=>call('proxy-test',{port:Number($('#proxyPort').value)})
$('#proxyPort').oninput=()=>{state.proxyStatus='';$('#proxyResult').textContent='Test and save changes before signing in.'}
$('#retry').onclick=()=>call('reset')
$('#exit').onclick=async()=>{
 if(!confirm('Stop the local server and clear current results?'))return
 await call('exit')
 clearTimeout(timer)
 sessionStorage.clear()
 document.body.replaceChildren(el('main','AccuUp closed. Run AccuUp Price Finder.exe to reopen.'))
}

$('#preferences').onclick=()=>show($('#config'))
$('#config').onclose=()=>{$('#secret').value=''}
dialog.onclose=()=>{$('#value').value=$('#hash').value=''}
$('#deep').onchange=()=>{
 const deep=$('#deep').value
 $('#botOptions').hidden=$('#deepBox').hidden||!['browse','keyboard'].includes(deep)
 $('#startBots').checked=false
 const hint=({
  off:'Search recent messages.',
  read:'Read catalog prices without pressing buttons.',
  browse:'Browse inline buttons in selected bots.',
  keyboard:'Keyboard options may be sent as messages.',
  manual:'Read the open menu of one bot without pressing buttons.'
 })[deep]
 $('#deep').title=hint
 $('#deepHint').textContent=hint
 $('#deepBox').dataset.depth=deep
}
$('#deep').onchange()
function updateUnits(){
 const one=Number($('#span').value)===1
 $('#unit').options[0].textContent=one?'hour':'hours'
 $('#unit').options[1].textContent=one?'day':'days'
}
$('#span').oninput=updateUnits
for(const id of ['unit','span']) {
 const field=$('#'+id)
 field.value=localStorage[id]||field.value
 field.onchange=()=>{localStorage[id]=field.value;$('#span').max=Math.floor(8760/Number($('#unit').value))}
}
$('#unit').onchange()
updateUnits()
async function luna(action,data){
 const out=$('#suggestions')
 out.textContent='Working…'
 try{
  const res=await fetch('/luna-'+action,{method:'POST',headers:{'Content-Type':'application/json','X-Key':token},body:JSON.stringify(data)})
  const result=await res.json()
  if(result.error){out.textContent=result.error;return}
  {
   state.luna=result.configured
   state.jev=result.jev
   out.textContent=state.luna?'Settings encrypted and saved. Automatic search enabled.':'Settings removed.'
   render()
  }
 }catch{out.textContent='Luna unavailable. Local matching is available.'}
}
$('#settings').onsubmit=e=>{
 e.preventDefault()
 luna('save',{endpoint:$('#endpoint').value,model:$('#model').value,key:$('#secret').value})
 $('#secret').value=''
}
$('#forget').onclick=()=>luna('clear',{})

function startSearch(data){
 tab='All'
 ascending=true
 resetFilters()
 $('#startBots').checked=false
 call('search',data)
}
const confirmDialog=$('#confirmSearch')
$('#cancelSearch').onclick=()=>confirmDialog.close()
$('#search').onsubmit=e=>{
 e.preventDefault()
 if(state.busy)return call('stop')
 const demo=$('#mode').value==='sample'
 if(!demo&&state.stage!=='ready')return show(dialog)
 if(!demo&&!selected.length)return openSources()
 const deep=$('#deepBox').hidden?'off':$('#deep').value
 const bots=selected.filter(k=>/^\d+$/.test(k))
 if(deep!=='off'&&(!bots.length||deep==='manual'&&selected.length!==1)){
  $('#error').textContent=deep==='manual'?'Select only the bot open in Telegram Web.':'Select a verified store bot.'
  return
 }
 const interactive=['browse','keyboard'].includes(deep)
 const startBots=interactive&&$('#startBots').checked
 const authorized=!demo&&state.jev
 const hours=Number($('#span').value)*Number($('#unit').value)
 const query=$('#query').value.trim()
 if(!query){$('#query').focus();return}
 const data={query,hours,demo,selected:[...selected],deep,permission:deep,startBots,approvedBots:bots,authorized,approvedSources:authorized?[...selected]:[]}
 if(!interactive&&!authorized)return startSearch(data)
 $('#scope').textContent=query+' · '+hours+'h · '+selected.length+(selected.length===1?' source':' sources')
 $('#botPermission').hidden=!interactive
 $('#aiPermission').hidden=!authorized
 if(interactive){
  $('#botNames').replaceChildren(...bots.map(k=>el('li',sourceLabel(state.channels[k])+' ('+k+')')))
  $('#botNotice').textContent='I verified these bots and allow up to 20 menu clicks each.'+
   (deep==='keyboard'?' Keyboard labels may be sent as messages.':'')+(startBots?' Send /start to each bot.':'')
 }
 if(authorized){
  $('#aiNotice').textContent='I confirm Telegram permits this use and everyone involved consents to sharing matching excerpts'+
   (interactive?', menu text, button labels and my query':'')+' with JEV via OpenRouter for this search. Text may contain personal details.'
  $('#cost').textContent='Up to two attempts per uncached offer'+(interactive?' + up to '+(10*bots.length)+' menu requests':'')+'.'
 }
 $('#approveSearch').onclick=()=>{confirmDialog.close();startSearch(data)}
 show(confirmDialog)
 $('#cancelSearch').focus()
}
call().then(()=>{
 if(launchMode==='web'&&state.stage==='setup'&&!state.busy){
  dialog.showModal()
  $('#openWeb').click()
 }
})
