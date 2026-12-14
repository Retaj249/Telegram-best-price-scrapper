import RFB from '/novnc/core/rfb.js'
const status=document.querySelector('span')
const key=sessionStorage.getItem('accuup-token')
document.querySelector('#reconnect').onclick=()=>location.reload()
try{
 const response=await fetch('/display-ticket',{method:'POST',headers:{'X-Key':key}})
 if(!response.ok)throw Error()
 const {ticket}=await response.json()
 const rfb=new RFB(document.querySelector('main'),'ws://'+location.host+'/display?t='+ticket)
 rfb.scaleViewport=true
 rfb.addEventListener('connect',()=>{status.textContent='Connected'})
 rfb.addEventListener('disconnect',()=>{status.textContent='Disconnected'})
}catch{
 status.textContent='Open this tab from the AccuUp dashboard.'
}
