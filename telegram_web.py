"""Telegram Web K connector. Only rendered UI, no session extraction or private APIs."""
import asyncio
import re
import os
import clash
from urllib.parse import urlsplit
from playwright.async_api import async_playwright, Error as BrowserError

WEB='https://web.telegram.org/k/'
ENGINE={'channel':'msedge'} if os.name=='nt' else {'executable_path':'/usr/bin/chromium'}
TABS='#folders-tabs .menu-horizontal-div-item, .folders-sidebar__folder-item'
PANEL='#column-left .folders-scrollable.active, #column-left .folders-scrollable.tabs-tab-active'
ROW='.chatlist-chat[data-peer-id]:not([data-sponsored="true"])'
HISTORY='#column-center .bubbles-scrollable:visible'
BUBBLE='.bubble[data-peer-id][data-mid][data-timestamp]'

class WebIssue(Exception):
    pass

class MissingSource(WebIssue):
    pass

def safe_page(url):
    p=urlsplit(url)
    return p.scheme=='https' and p.netloc=='web.telegram.org' and p.path in ('/k','/k/')

def message_link(peer,mid):
    if int(peer)<0 and 0<mid<2**33 and mid%(2**32):
        return f'https://t.me/c/{abs(int(peer))}/{mid%(2**32)}'
    return WEB+'#'+str(peer)

def web_target(link):
    """Convert only known, application-generated message and bot links."""
    bot=re.fullmatch(re.escape(WEB)+r'#([1-9]\d{0,16})',link)
    if bot:
        return bot[1],None
    channel=re.fullmatch(r'https://t\.me/c/([1-9]\d{0,16})/([1-9]\d{0,9})',link)
    if channel:
        return '-'+channel[1],int(channel[2])
    public=re.fullmatch(r'https://t\.me/([A-Za-z][A-Za-z0-9_]{2,31})(?:/([1-9]\d{0,9}))?',link)
    if public:
        return '@'+public[1],int(public[2]) if public[2] else None
    raise WebIssue('Invalid Telegram link. Search again.')

class WebClient:
    def __init__(self,profile):
        self.profile=profile
        self.driver=self.context=self.page=None
        self.port=None

    async def close(self):
        try:
            if self.context:
                await self.context.close()
        except BrowserError:
            pass
        finally:
            if self.driver:
                await self.driver.stop()
            self.driver=self.context=self.page=None

    async def ensure_context(self,port):
        if not self.context or not self.context.browser or not self.context.browser.is_connected() or self.port!=port:
            await self.close()
            self.driver=await async_playwright().start()
            self.port=port
            self.context=await self.driver.chromium.launch_persistent_context(
                str(self.profile),**ENGINE,headless=False,
                proxy={'server':f'socks5://{clash.HOST}:{port}'},
                viewport={'width':1280,'height':800},accept_downloads=False,
                args=['--disable-background-timer-throttling']+([] if os.name=='nt' else ['--window-position=0,0','--window-size=1340,920','--no-first-run']))
            self.page=next((p for p in self.context.pages if p.url=='about:blank'),None)
            if self.page is None:
                self.page=await self.context.new_page()
            self.page.set_default_timeout(6000)

    async def open(self,port):
        await self.ensure_context(port)
        if not self.page or self.page.is_closed() or (self.page.url!='about:blank' and not safe_page(self.page.url)):
            self.page=await self.context.new_page()
            self.page.set_default_timeout(6000)
        await self.page.bring_to_front()
        if not safe_page(self.page.url):
            await self.page.goto(WEB,wait_until='domcontentloaded',timeout=30000)
        self.guard()

    async def show_offer(self,link,port):
        peer,mid=web_target(link)
        await self.ensure_context(port)
        viewer=await self.context.new_page()
        target=WEB+'#'+peer+(f'?message={mid}' if mid else '')
        try:
            await viewer.goto(target,wait_until='domcontentloaded',timeout=15000)
            await viewer.bring_to_front()
            if not safe_page(viewer.url):
                raise WebIssue('Telegram Web K is unavailable. Check Clash.')
            selector='.bubble[data-peer-id][data-mid]'
            if not peer.startswith('@'):
                selector+=f'[data-peer-id="{peer}"]'
            if mid:
                selector+=f':is([data-mid="{mid}"],[data-mid="{mid+2**32}"])'
            bubble=viewer.locator(HISTORY).locator(selector+':visible').first
            await bubble.wait_for(state='visible',timeout=14000)
            if mid:
                await bubble.scroll_into_view_if_needed(timeout=3000)
                await bubble.evaluate("""e=>e.animate(
                    [{outline:'3px solid #40d9ac',outlineOffset:'2px'},
                     {outline:'3px solid transparent',outlineOffset:'2px'}],
                    {duration:4500}) && true""")
            return viewer
        except BrowserError as exc:
            if viewer.is_closed():
                raise WebIssue('Offer tab was closed.') from exc
            raise WebIssue('Could not verify the message. Check the Telegram Web tab, account access and Clash.') from exc

    def guard(self):
        if not self.page or self.page.is_closed() or not safe_page(self.page.url):
            raise WebIssue('Open Telegram Web again and keep its window on Web K.')

    async def signed_in(self):
        self.guard()
        return await self.page.locator('#column-left .chatlist-chat:visible').count()>0

    async def folder(self):
        self.guard()
        tabs=self.page.locator(TABS)
        for _ in range(12):
            for tab in await tabs.all():
                if not await tab.is_visible():
                    continue
                label=await tab.evaluate("""e=>{
                  const n=e.cloneNode(true);
                  n.querySelectorAll('.badge,.badge-count,.unread-count').forEach(x=>x.remove());
                  return n.textContent
                }""")
                if re.fullmatch(r'[\W_]*digital[\W_]*\d*[\W_]*',label.strip(),re.I):
                    if not await self.active(tab):
                        await tab.click()
                        await asyncio.sleep(.8)
                    if await self.active(tab):
                        return tab
            await asyncio.sleep(.3)
        raise WebIssue('Digital folder not found. Make its tab visible in Telegram Web K and retry.')

    async def active(self,tab):
        return await tab.evaluate("e=>e.classList.contains('active')||e.classList.contains('folders-sidebar__folder-item--selected')")

    async def panel(self):
        panel=self.page.locator(PANEL)
        if await panel.count()!=1:
            panel=self.page.locator('#column-left .folders-scrollable:visible')
        if await panel.count()!=1:
            raise WebIssue('Cannot identify the active Digital list. Keep the folder visible and retry.')
        return panel

    async def discover(self,target=None):
        tab=await self.folder()
        panel=await self.panel()
        await panel.locator(ROW).first.wait_for(state='attached')
        await panel.evaluate('e=>e.scrollTop=0')
        await asyncio.sleep(.35)
        found={}
        stable=0
        for _ in range(80):
            self.guard()
            if not await self.active(tab):
                raise WebIssue('Folder changed. Refresh Digital before searching.')
            before=len(found)
            items=await panel.locator(ROW).evaluate_all("""rows=>rows.map(r=>[
                r.dataset.peerId,
                (r.querySelector('.dialog-title .peer-title,.row-title .peer-title,.peer-title,.dialog-title,.row-title')?.innerText||'').split('\\n')[0].trim()
            ])""")
            for peer,name in items:
                if not re.fullmatch(r'-?[1-9]\d{0,16}',peer) or (not name and target!=peer):
                    continue
                if target==peer:
                    row=panel.locator(f'.chatlist-chat[data-peer-id="{peer}"]:not([data-sponsored="true"])')
                    await row.first.scroll_into_view_if_needed(timeout=2800)
                    if not await self.active(tab):
                        raise WebIssue('Digital folder changed.')
                    await row.first.click(timeout=3500)
                    return
                found[peer]=name
            end=await panel.evaluate("""e=>{
                e.scrollBy(0,Math.max(120,e.clientHeight*.75));
                return e.scrollTop+e.clientHeight>=e.scrollHeight-3
            }""")
            stable=stable+1 if end and len(found)==before else 0
            if target and stable<4 and end:
                await asyncio.sleep(.45)
                continue
            if stable>=2:
                break
            await asyncio.sleep(.38)
        if target:
            raise MissingSource('Selected source is no longer visible in Digital.')
        if not found or stable<2:
            raise WebIssue('Digital list did not finish loading. Refresh and retry.')
        return found

    async def latest(self,peer):
        for attempt in range(2):
            try:
                return await self.open_latest(peer)
            except (WebIssue,BrowserError):
                if attempt:
                    raise
                await asyncio.sleep(1.1)

    async def open_latest(self,peer):
        await self.discover(peer)
        await asyncio.sleep(.65)
        area=self.page.locator(HISTORY)
        if await area.count()!=1:
            raise WebIssue('Message view unavailable.')
        own=f'{BUBBLE}[data-peer-id="{peer}"]'
        await area.locator(own).first.wait_for(state='attached',timeout=9000)
        for _ in range(4):
            self.guard()
            down=self.page.locator('#column-center .bubbles-go-down:not(.hide):visible')
            if not await down.count():
                break
            await down.first.click(timeout=3000)
            await asyncio.sleep(.8)
        if await down.count():
            raise WebIssue('Could not verify the latest messages.')
        await area.evaluate('e=>e.scrollTop=e.scrollHeight')
        await asyncio.sleep(.55)
        return area

    async def read(self,peer,cutoff,button_reader=None):
        area=await self.latest(peer)
        seen=set()
        stagnant=0
        for _ in range(400):
            self.guard()
            batch=await area.evaluate("""(box,[selector,peer])=>{
              if(box.closest('.no-forwards,.is-protected')||box.querySelector('.bubbles-inner.no-forwards'))return null;
              const data=[];
              for(const b of box.querySelectorAll(selector)){
                if(b.dataset.peerId!==peer||b.matches('.is-date,.is-sponsored,.service,.is-service')||
                   b.closest('.bubbles-remover')||!b.getClientRects().length)continue;
                const original=b.querySelector('.message');
                let text='';
                if(original&&!b.matches('.is-out,.is-outgoing,.no-forwards,.is-expired,.is-restricted,.is-view-once')&&
                    !b.querySelector('.time-delete,.message-ttl,.is-spoiler,.no-forwards')&&
                    getComputedStyle(original).userSelect!=='none'){
                  const copy=original.cloneNode(true);
                  copy.querySelectorAll('.time,.reply,.reply-wrapper,.webpage,.reactions,.message-tail,.bubble-name,.sender-title,button').forEach(e=>e.remove());
                  copy.querySelectorAll('br').forEach(e=>e.replaceWith('\\n'));
                  text=copy.textContent.trim().slice(0,10000);
                }
                const labels=text&&selector&&b.querySelector('.reply-markup-button')?
                   [...b.querySelectorAll('.reply-markup-button')].map(x=>(x.querySelector('.reply-markup-button-text')||x).innerText.trim().slice(0,240)):[];
                data.push([Number(b.dataset.mid),Number(b.dataset.timestamp),text,labels])
              }
              return data
            }""",[BUBBLE,peer])
            if not batch:
                raise WebIssue('History unavailable or protected.')
            previous=len(seen)
            for mid,stamp,body,labels in sorted(batch,key=lambda x:x[1],reverse=True):
                if not mid or not stamp or stamp<1000000000 or stamp>10000000000 or mid in seen:
                    continue
                seen.add(mid)
                if body and stamp>cutoff:
                    yield body,message_link(peer,mid),stamp
                    if button_reader and labels:
                        button_reader(body,labels,message_link(peer,mid),stamp)
            if any(1000000000<t<=cutoff for _,t,_,_ in batch):
                return
            moved=await area.evaluate("""e=>{
                const before=e.scrollTop;
                e.scrollTop=Math.max(0,before-Math.max(200,e.clientHeight*.92));
                return Math.abs(before-e.scrollTop)>1
            }""")
            stagnant=stagnant+1 if len(seen)==previous and not moved else 0
            if stagnant>=8:
                raise WebIssue('Could not confirm the full time window.')
            await asyncio.sleep(.32 if moved else .95)
        raise WebIssue('History traversal limit reached.')
