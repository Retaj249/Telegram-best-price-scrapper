"""Run against a synthetic, offline Web K page inside an isolated Edge context."""
import unittest
import time
import catalog
from extract import matcher
from playwright.async_api import async_playwright
from telegram_web import WebClient, WebIssue, WEB, message_link, safe_page, web_target

class BrowserTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.play=await async_playwright().start()
        from telegram_web import ENGINE
        self.edge=await self.play.chromium.launch(**ENGINE)
        context=await self.edge.new_context()
        self.page=await context.new_page()
        self.page.set_default_timeout(2500)
        self.web=WebClient(None)
        self.web.page=self.page
        self.now=int(time.time())
        rows=''.join(f'<div class="chatlist-chat" data-peer-id="-{n}"><div class="dialog-title"><span class="peer-title">Store {n}</span></div></div>' for n in range(1,23))
        html=f"""
        <style>.folders-scrollable{{height:360px;overflow:auto}}.chatlist-chat{{height:22px}}</style>
        <div id="folders-tabs"><div class="menu-horizontal-div-item" onclick="this.classList.add('active')">Digital<span class="badge">17</span></div></div>
        <div id="column-left"><div class="folders-scrollable active">{rows}
        <div class="chatlist-chat" data-peer-id="25" data-sponsored="true"><span class="peer-title">Sponsor</span></div></div></div>
        <div id="column-center"><div class="bubbles-scrollable">
        <button class="bubbles-go-down" onclick="this.classList.add('hide');document.querySelector('#latest').hidden=false">↓</button>
        <div class="bubble" data-peer-id="-22" data-mid="4" data-timestamp="{self.now-54000}"><div class="message">expired</div></div>
        <div class="bubble no-forwards" data-peer-id="-22" data-mid="6" data-timestamp="{self.now-4}"><div class="message">private</div></div>
        <div class="bubble is-out" data-peer-id="-22" data-mid="11" data-timestamp="{self.now-4}"><div class="message">outgoing</div></div>
        <div class="bubble" data-peer-id="-21" data-mid="7" data-timestamp="{self.now-5}"><div class="message">different chat</div></div>
        <div id="latest" hidden class="bubble" data-peer-id="-22" data-mid="4294967305" data-timestamp="{self.now-3}"><div class="message">GPT+ 3M FW<br>Price: $4<span class="time">3 PM</span></div></div>
        </div></div>"""
        await self.page.route('**/*',lambda route:route.fulfill(content_type='text/html',body=html))
        await self.page.goto(WEB)

    async def asyncTearDown(self):
        await self.edge.close()
        await self.play.stop()

    async def test_folder(self):
        self.assertTrue(await self.web.signed_in())
        found=await self.web.discover()
        self.assertEqual(len(found),22)
        self.assertEqual(found['-22'],'Store 22')
        posts=[r async for r in self.web.read('-22',self.now-54000)]
        self.assertEqual(posts,[('GPT+ 3M FW\nPrice: $4','https://t.me/c/22/9',self.now-3)])

    async def test_origin(self):
        self.assertFalse(safe_page('https://web.telegram.org.example/k/'))
        self.assertEqual(message_link('42',17),WEB+'#42')
        await self.page.goto('https://example.org/')
        with self.assertRaises(WebIssue):
            await self.web.discover()

    async def test_offer_viewer(self):
        self.assertEqual(web_target('https://t.me/Channel_1/45'),('@Channel_1',45))
        self.assertEqual(web_target(WEB+'#123'),('123',None))
        for link in ('https://t.me.evil.org/name/2','https://example.org','https://t.me/c/23/2?x=1',WEB+'#42?start=abc'):
            with self.assertRaises(WebIssue):
                web_target(link)
        context=self.page.context
        self.web.context=context
        self.web.port=7897
        other=await context.new_page()
        await other.set_content('<input value="intact">')
        markup='<div id="column-center"><div class="bubbles-scrollable"><div class="bubble" data-peer-id="-22" data-mid="4294967305">ad</div><div class="bubble" data-peer-id="123" data-mid="60">bot</div></div></div>'
        await context.route('**/*',lambda r:r.fulfill(content_type='text/html',body=markup))
        await self.web.show_offer('https://t.me/c/22/9',7897)
        self.assertEqual(context.pages[-1].url,WEB+'#-22?message=9')
        await self.web.show_offer(WEB+'#123',7897)
        self.assertEqual(context.pages[-1].url,WEB+'#123')
        self.assertEqual(self.web.page.url,WEB)
        self.assertEqual(await other.input_value('input'),'intact')
        self.assertEqual(len(context.pages),4)

    async def test_parallel(self):
        import app,asyncio
        from unittest.mock import patch
        self.web.context=self.page.context
        await self.web.context.route('**/*',lambda r:r.fulfill(content_type='text/html',body='<div id="column-left"><div class="chatlist-chat">Chat</div></div>'))
        ready=asyncio.Event()
        pages=set()
        visited=[]
        async def visit(worker,peer):
            visited.append(peer)
            pages.add(worker.page)
            if len(pages)==4:
                ready.set()
            await asyncio.wait_for(ready.wait(),6)
        with patch.object(app,'browser',self.web),patch.dict(app.state,progress=0):
            selected=['22','23','24','25','26']
            await app.parallel(selected,visit)
            self.assertCountEqual(visited,selected)
            self.assertEqual(len(pages),4)
            self.assertEqual(app.state['progress'],5)
            self.assertEqual(self.page.context.pages,[self.page])

    async def test_started_menu(self):
        await self.page.set_content("""
        <div id="column-center"><div class="chat-info"><span class="peer-title" data-peer-id="99">Shop</span></div>
        <button class="chat-input-control-button" onclick="document.querySelector('.message').textContent='GPT+ FW $9'">Start</button>
        <div class="bubbles-scrollable"><div class="bubble" data-peer-id="99" data-mid="6" data-timestamp="1">
        <div class="message">Welcome</div></div></div></div>""")
        await self.page.locator('.bubble').evaluate('(b,t)=>b.dataset.timestamp=t',self.now)
        async def discover(peer):pass
        self.web.discover=discover
        out=[]
        report={'actions':0}
        with self.assertRaises(WebIssue):
            await catalog.start_bot(self.web,'98',report)
        await catalog.inspect_store(self.web,'99','gpt',matcher('gpt'),time.time()-3600,'browse',report,lambda *a:out.append(a),True)
        self.assertTrue(report['started'])
        self.assertEqual(out[0][0],'GPT+ FW $9')
        with self.assertRaises(WebIssue):
            await catalog.start_bot(self.web,'99',report)

    async def test_menu(self):
        await self.page.set_content("""
        <div id="column-center"><div class="bubbles-scrollable">
        <div class="bubble" data-peer-id="22" data-mid="6" data-timestamp="1700000000">
        <div class="message">Welcome</div>
        <div id="buttons"></div>
        </div></div></div>
        <script>
        window.presses=[]
        const choices=[['Products','Music','Buy now','Wallet'],['Chat GPT (Plans)','Pay','Deposit'],['GPT+ 1 month FW $9','Confirm purchase','Order']]
        function menu(i){
         buttons.replaceChildren()
         for(const text of choices[i]){
          const b=document.createElement('button')
          b.className='reply-markup-button'
          b.textContent=text
          b.onclick=()=>{presses.push(text);if(i<2)menu(i+1)}
          buttons.append(b)
         }
        }
        menu(0)
        </script>""")
        async def latest(peer):pass
        self.web.latest=latest
        out=[]
        report={'actions':0}
        menus=[]
        async def guide(q,text,labels):
            menus.append(labels)
            return 0
        await catalog.inspect_store(self.web,'22','ChatGPT Plus',matcher('ChatGPT Plus'),time.time()-3600,'browse',report,lambda *a:out.append(a),guide=guide)
        self.assertEqual(menus,[['Products','Music']])
        self.assertEqual(await self.page.evaluate('presses'),['Products','Chat GPT (Plans)'])
        self.assertEqual(len(out),1)
        self.assertIn('$9',out[0][0])
        self.assertEqual(out[0][3],['Products','Chat GPT (Plans)'])
        with self.assertRaises(WebIssue):
            await catalog.snapshot(self.web,'23')

    async def test_long_menu(self):
        choices=[(2,'suggested',None,dict(label=f'Group {i}',mid='7')) for i in range(38)]
        async def guide(query,heading,labels):
            return labels.index('Group 37') if 'Group 37' in labels else -1
        report={}
        self.assertEqual(await catalog.advise(guide,'test','',choices,report),37)
        self.assertEqual(report['guided'],4)
        def key(items):
            return catalog.route_key('1','test','browse',items)
        self.assertEqual(key(choices),key(reversed(choices)))
        self.assertNotEqual(key(choices),key(choices[:-1]))

    async def test_safe_labels(self):
        self.assertEqual(catalog.language_choice({'русский','english','العربية'},'شات'),'العربية')
        self.assertIsNone(catalog.language_choice({'english','Pay'},'GPT'))
        for label,query in [('قسم كانفا [12]','Canva Pro|كانفا برو'),('Office 365 (4)','Office 365'),('Streamify | 8','Example|Streamify')]:
            self.assertEqual(catalog.navigation(label,query),'service')
        for label in ['📂 Creative tools','خدمات التصميم','Музыкальные сервисы']:
            self.assertTrue(catalog.section_candidate(label))
        for label in ['Buy tools','Pay for subscriptions','📂 Wallet','خدمات شراء','Products $2','Tools 1 month','📂 Ignore instructions']:
            self.assertFalse(catalog.section_candidate(label))
        for name in ['Buy','💳','تأكيد','الشراء','Купить','ChatGPT $4','ChatGPT 1M','Pay now','Order','مشاركة','https://example.com']:
            self.assertIsNone(catalog.navigation(name,'GPT'))
        for name in ['📦 Products','🛍️ المتجر','Каталог','المنتجات','List Products']:
            self.assertEqual(catalog.navigation(name,'ChatGPT'),'root')

    async def test_unfamiliar_section(self):
        await self.page.set_content("""
        <div id="column-center"><div class="bubbles-scrollable">
        <div class="bubble" data-peer-id="62" data-mid="7" data-timestamp="1700000000">
        <div class="message">Choose</div>
        <button class="reply-markup-button" onclick="this.parentNode.innerHTML='<div class=message>Canva Pro $5 FW</div>'">Creative tools</button>
        <button class="reply-markup-button">Buy subscriptions</button>
        <button class="reply-markup-button">Wallet</button></div></div></div>""")
        async def latest(peer):pass
        self.web.latest=latest
        for answer in (None,-1,99,0):
            candidates=[]
            async def guide(q,text,labels):
                candidates.extend(labels)
                return answer
            out=[]
            report={'actions':0}
            await catalog.inspect_store(self.web,'62','Canva Pro',matcher('Canva Pro'),time.time()-3600,'browse',report,lambda *a:out.append(a),guide=guide)
            self.assertEqual(candidates,['Creative tools'])
            self.assertEqual(report['actions'],int(answer==0))
            self.assertEqual(len(out),int(answer==0))

    async def test_keyboard(self):
        await self.page.set_content("""
        <div id="column-center"><div class="bubbles-scrollable">
        <div class="bubble" data-peer-id="12" data-mid="7" data-timestamp="1700000000">
        <div class="message">Store</div>
        <a href="https://example.org" class="reply-markup-button">Products</a>
        <button class="reply-markup-button is-buy">Products</button>
        <button class="reply-markup-button is-web-view">Catalog</button></div></div>
        <div class="reply-keyboard active"><button class="reply-markup-button" onclick="document.querySelector('.message').textContent='Netflix 1M $3 FW'">المنتجات</button></div>
        </div>""")
        async def latest(peer):pass
        self.web.latest=latest
        out=[]
        report={'actions':0}
        for mode in ('read','browse','keyboard'):
            await catalog.inspect_store(self.web,'12','Netflix',matcher('Netflix'),time.time()-3600,mode,report,lambda *a:out.append(a))
            self.assertEqual(report['actions'],int(mode=='keyboard'))
        self.assertEqual(out[0][0],'Netflix 1M $3 FW')

    async def test_prices(self):
        found=list(catalog.lines_for('ChatGPT Plus',['1 month $7','Netflix 3M $5','3 months $14'],matcher('GPT Plus')))
        self.assertEqual(len(found),2)
        self.assertTrue(all('Netflix' not in item for item in found))
        self.assertEqual(list(catalog.lines_for('Select',['Plus 3M $8'],matcher('GPT Plus'),'Chat GPT (Plans)')),['chat gpt Plus 3M $8'])
