import asyncio, unittest, time
from unittest.mock import patch
from types import SimpleNamespace
from aiohttp import web
import app
from extract import parse,matcher

class Checks(unittest.TestCase):
    def test_stock_survives_menu_replacement(self):
        with patch.dict(app.stock_history,{},clear=True):
            app.web_stock('1',10000,1).read('Cloud Pro sold out',9990)
            self.assertIn('cloudpro',app.web_stock('1',10010,1).events)
            self.assertFalse(app.web_stock('2',10010,1).events)
            self.assertFalse(app.web_stock('1',14000,1).events)

    def test_display_ticket(self):
        import desktop
        with patch.dict(desktop.tickets,{},clear=True):
            with patch.object(desktop.time,'monotonic',return_value=1):
                old=desktop.ticket()
            with patch.object(desktop.time,'monotonic',return_value=20):
                fresh=desktop.ticket()
                self.assertNotIn(old,desktop.tickets)
                self.assertNotEqual(old,fresh)
                self.assertGreater(desktop.tickets.pop(fresh),20)

    def test_proxy(self):
        from unittest.mock import AsyncMock
        for invalid in (0,65536,'7897',None):
            with self.assertRaises(ValueError):
                app.clash.proxy(invalid)
        with patch.object(app,'client',None),patch.object(app,'TelegramClient') as ctor:
            ctor.return_value.connect=AsyncMock()
            asyncio.run(app.connect(100,'fake'))
            self.assertEqual(ctor.call_args.kwargs['proxy'],dict(proxy_type='socks5',addr=app.clash.HOST,port=app.state['proxyPort'],rdns=True))
            ctor.return_value.send_code_request.assert_not_called()

    def test_proxy_failure(self):
        with patch.dict(app.state),patch.object(app.clash,'check',side_effect=OSError()),patch.object(app,'TelegramClient') as ctor:
            port=app.state['proxyPort']
            asyncio.run(app.run('proxy-test',{'port':12345}))
            self.assertEqual(app.state['proxyPort'],port)
            self.assertIn('Clash',app.state['error'])
            ctor.assert_not_called()
    def test_store_templates(self):
        cases=[
            ('Demo 1 tháng BH 7 Ngày\nCurrent stock: 18\nGiá: 35.000đ',35000,'VND','1 months','With'),
            ('Demo 2M (W5D)\nAdded: 4\nPrice: $2.30 USDT',2.3,'USDT','2m','With'),
            ('Demo 30D non warranty\n────\nPrice: $2',2,'USD','30d','Without'),
            ('Demo 1M NW\nServer 5\nAdded: 13\nPrice from: 1.65 USD',1.65,'USD','1m','Without'),
            ('Demo 1M (FW)\n$9 → $4 USDT',4,'USDT','1m','With'),
            ('Demo 2M\nNow: 3 USD\nWas: 5 USD',3,'USD','2m','Review')]
        for body,value,code,term,status in cases:
            row,=parse(body,matcher('Demo'))
            self.assertEqual((row['amount'],row['currency'],row['term'],row['group']),(value,code,term,status))
            self.assertEqual(row['from_price'],'Price from' in body)
        row,=parse('Demo 1 month warranty 15 days\nPrice: $5',matcher('Demo'))
        self.assertEqual(row['warranty'],'warranty 15 days')
        self.assertFalse(list(parse('Purchase confirmed\nDemo 1M\nPrice: $12',matcher('Demo'))))
        plans=list(parse('Demo\nAvailable plans\n1 month\n$2\nPro 3 months\n$4',matcher('Demo')))
        self.assertEqual([r['term'] for r in plans],['1 month','3 months'])

    def test_store_scope(self):
        with patch.dict(app.state,rows=[],duplicates=0):
            seen={}
            def add(body,link,t,bot=False):
                app.add(body,'Store',link,t,seen,20,1,matcher('capcut pro'),bot)
            for link in ['https://t.me/a/1','https://t.me/b/1','https://t.me/b/2']:
                add('CapCut Pro $9',link,5)
            self.assertEqual(len(app.state['rows']),2)
            add('+20 accounts added for CapCut Pro 6M Individual (FW)\nPrice: $9.00\nAvailable: 30 accounts','shop',7,True)
            self.assertEqual(app.state['rows'][-1]['stock'],30)
            add('CapCut Pro 6M Individual (FW) - $9.00 (Stock: 28)','shop',8,True)
            self.assertEqual(len(app.state['rows']),3)
            self.assertEqual(app.state['rows'][-1]['stock'],28)

    def test_parallel_cache(self):
        import storage, tempfile
        from pathlib import Path
        async def check():
            active=peak=calls=0
            async def request(session,config,payload):
                nonlocal active,peak,calls
                active+=1
                calls+=1
                peak=max(peak,active)
                await asyncio.sleep(.03)
                active-=1
                if '$7' in payload['state']:
                    raise ValueError()
                return {k:dict(choice=v,confidence=.95) for k,v in
                        dict(coverage='full',term='m1',account='unknown',intent='sale',selling='p0').items()}
            def batch():
                return [dict(next(parse('Test $'+str(i),matcher('test'))),usd=i) for i in range(4,9)]
            cfg=dict(endpoint='https://openrouter.ai/api/v1/chat/completions',key='sk-or-fake')
            with patch.object(app.luna,'settings',return_value=cfg),patch.object(app.jev,'request',request):
                rows=batch()
                await app.jev.classify(None,rows,lambda n:None)
                self.assertEqual((peak,calls),(3,5))
                self.assertEqual(rows[3]['analysisSource'],'Local fallback')
                again=batch()
                await app.jev.classify(None,again,lambda n:None)
                self.assertEqual(calls,6)
                self.assertEqual(sum(r['analysisSource']=='Cache' for r in again),4)
                self.assertNotIn(b'confidence',(storage.home/'finder.sqlite3').read_bytes())
        with tempfile.TemporaryDirectory() as d,patch.object(storage,'home',Path(d)):
            asyncio.run(check())

    def test_restock(self):
        with patch.dict(app.state,rows=[],duplicates=0):
            seen={}
            for n in [7,10]:
                app.add(f'Demo 1M FW\nAdded: {n}\nCurrent stock: {n+5}\nPrice: $4','A',None,n,seen,20,1,matcher('demo'))
            self.assertEqual(app.state['duplicates'],1)
            self.assertEqual(app.state['rows'][0]['stamp'],10)

    def test_digital_discovery(self):
        t=app.types
        class Fake:
            async def __call__(self,request):
                return SimpleNamespace(filters=[SimpleNamespace(title=SimpleNamespace(text='digital'),include_peers=[
                    t.InputPeerUser(5,1),t.InputPeerUser(6,1),t.InputPeerChannel(8,1)],pinned_peers=[])])
            async def iter_dialogs(self):
                for uid,bot in [(5,True),(6,False),(7,True)]:
                    yield SimpleNamespace(id=uid,entity=t.User(uid,bot=bot,username='demo'),name='demo')
                yield SimpleNamespace(id=-1000000000008,entity=t.Channel(8,'Test',None,None,megagroup=True),name='Test')
        with patch.dict(app.state),patch.object(app,'sources',{}),patch.object(app,'client',Fake()),patch.object(app,'save'):
            asyncio.run(app.discover())
            self.assertEqual(set(app.sources),{'bot-5','8'})
    def test_decision(self):
        import jev
        row=next(parse('GPT+ $12\nPrivate acc\nFW',matcher('GPT')))
        row.update(usd=12)
        answers={k:dict(choice=v,confidence=.93) for k,v in
                 dict(coverage='full',term='m3',account='private',intent='sale').items()}
        jev.apply(row,answers)
        self.assertEqual((row['group'],row['monthly'],row['account']),('With',4,'Private'))
        answers['coverage']['confidence']=.58
        jev.apply(row,answers)
        self.assertEqual(row['group'],'Review')
        self.assertNotIn('seller',jev.sanitize('@seller https://t.me/seller hello'))

    def test_automatic_search(self):
        from unittest.mock import AsyncMock
        async def search(*args):
            app.state.update(rows=[dict(uncertain=False),dict(uncertain=True)],status='Search complete')
        with patch.dict(app.state,stage='ready',transport='web'),patch.object(app,'sources',{'22':'Store'}),patch.object(app,'has_jev',return_value=True),patch.object(app,'search',search),patch.object(app,'luna_path') as path,patch.object(app.luna,'suggest',new=AsyncMock(return_value=[])) as expand,patch.object(app.jev,'classify',new=AsyncMock()) as send:
            path.exists.return_value=True
            data=dict(query='gpt',hours=12,selected=['22'],approvedSources=['22'])
            asyncio.run(app.run('search',data))
            expand.assert_awaited_once()
            send.assert_not_awaited()
            asyncio.run(app.run('search',dict(data,authorized=True)))
            send.assert_awaited_once()
            self.assertTrue(send.await_args.args[1][0]['uncertain'])
            send.side_effect=RuntimeError()
            asyncio.run(app.run('search',dict(data,authorized=True)))
            self.assertIn('local extraction',app.state['status'])

    def test_multiline(self):
        row=next(parse('GPT+ 3M\nPrivate acc\nFW replacement\n12$',matcher('GPT')))
        self.assertEqual((row['group'],row['term'],row['account']),('With','3m','Private'))
    def test_multilingual(self):
        for alias in ('GPT','Chat GPT','جي بي تي','شات جي بي تي','ЧатГПТ','Чат Джи Пи Ти','ГПТ','чат-гпт'):
            for tag,status in [('FW','With'),('fullwarrantly','With'),('Full Warranty','With'),
                               ('No FW','Without'),('без гарантии','Without'),('FW?','Review'),
                               ('полная гарантия','With'),('FW no warranty','Review')]:
                with self.subTest(alias=alias,tag=tag):
                    row=next(parse(f'{alias} 500 ₽ {tag}',matcher('chatgpt')))
                    self.assertEqual(row['group'],status)
        for text in ('куплю GPT 500 ₽','Looking for GPT $8','مطلوب جي بي تي 5 USD','AutoGPT $7'):
            self.assertFalse(list(parse(text,matcher('chatgpt'))))
        self.assertFalse(list(parse('GPT Pro $60',matcher('ChatGPT Plus'))))

    def test_repost(self):
        seen={}
        with patch.dict(app.state,rows=[],duplicates=0):
            for n,text in enumerate(['GPT+ $5 monthly FW','ChatGPT Plus 1 month 5 USD fullwarrantly',
                                     'GPT Pro $5 monthly FW','GPT+ $6 monthly FW',
                                     'GPT+ $5 yearly FW','GPT+ $5 monthly no warranty']):
                app.add(text,'shop',None,100+n,seen,110,1,matcher('GPT'))
            self.assertEqual(app.state['duplicates'],1)
            self.assertEqual(len(app.state['rows']),5)
            self.assertEqual(app.state['rows'][0]['stamp'],101)

    def test_luna(self):
        import tempfile,luna
        self.assertEqual(luna.compatible('GPT Plus',['GPT','GPT Pro','ГПТ плюс','GPT+']),['ГПТ плюс','GPT+'])
        from unittest.mock import MagicMock,AsyncMock
        with tempfile.TemporaryDirectory() as directory:
            path=app.Path(directory)/'test.bin'
            with self.assertRaises(ValueError):
                luna.configure(path,'http://example.org','test','fake-test-key')
            luna.configure(path,'https://example.org/v1/chat/completions','test','fake-test-key')
            self.assertNotIn(b'fake-test-key',path.read_bytes())
            with patch.object(luna,'ClientSession') as factory:
                post=factory.return_value.__aenter__.return_value.post=MagicMock()
                response=post.return_value.__aenter__.return_value
                response.status=200
                response.json=AsyncMock(return_value={'choices':[{'message':{'content':'{"aliases":["ГПТ","GPT","GPT","<script>"]}'}}]})
                self.assertEqual(asyncio.run(luna.suggest(path,'ChatGPT')),['ГПТ','GPT'])
                self.assertEqual(post.call_args.kwargs['json']['messages'][1],{'role':'user','content':'ChatGPT'})
            luna.cache.clear()
    def test_boundary(self):
        self.assertFalse(app.recent(0,3600,1))
        self.assertTrue(app.recent(1,3600,1))
        self.assertFalse(app.recent(3601,3600,1))
    def test_offers(self):
        cases=[
         ('Canva Pro','كانفا برو ١٢ شهر ٣٫٥ دينار أردني بدون ضمان','JOD',3.5,'Without'),
         ('Snapchat Plus','Snap+ 3 months €12 warranty?','EUR',12,'Review'),
         ('Netflix','Нетфликс 1 месяц 500 руб без гарантии','RUB',500,'Without'),
         ('example','Example monthly £2.49 warranty included','GBP',2.49,'With'),
         ('netflix','Netflix\n1 month $5\n3 months $10','USD',5,'Review'),
         ('netflix','Netflix 9 ريال','ريال',9,'Review')]
        for name,body,code,value,group in cases:
            r=next(parse(body,matcher(name)))
            self.assertEqual((r['currency'],r['amount'],r['group']),(code,value,group))
        self.assertFalse(list(parse('Netflix $10',matcher('Canva Pro'))))
    def test_protection(self):
        secret=app.protect(b'fake')
        self.assertNotEqual(secret,b'fake')
        self.assertEqual(app.reveal(secret),b'fake')
    def test_channel(self):
        class Fake:
            async def get_entity(self,c):
                return SimpleNamespace(noforwards=False,left=False,restricted=False,broadcast=True,title='Test',username=None)
            async def iter_messages(self,*args,**kw):
                for age,protected in [(1,True),(2,False),(3,False),(16,False)]:
                    yield SimpleNamespace(id=age,raw_text='Netflix $5 monthly',noforwards=protected,ttl_period=None,restriction_reason=None,date=app.datetime.fromtimestamp(time.time()-age*3600,app.timezone.utc))
        with patch.object(app,'client',Fake()),patch.object(app,'sources',{'123':SimpleNamespace(title='Test')}),patch.object(app,'last_rate',time.time()):
            asyncio.run(app.search('Netflix',12,False,['123']))
            self.assertEqual(len(app.state['rows']),1)
            self.assertEqual(app.state['rows'][0]['link'],'https://t.me/c/123/2')
            self.assertEqual(app.state['duplicates'],1)

async def browser():
    app.port=17463
    app.origin='http://127.0.0.1:17463'
    app.rates={'USD':1, 'JOD':.71, 'RUB':83}
    app.last_rate=time.time()
    from playwright.async_api import async_playwright
    server=web.Application()
    server.router.add_route('*','/{tail:.*}',app.handler)
    runner=web.AppRunner(server)
    await runner.setup()
    await web.TCPSite(runner,'127.0.0.1',app.port).start()
    async with async_playwright() as p:
        from telegram_web import ENGINE
        b=await p.chromium.launch(**ENGINE)
        page=await b.new_page()
        browser_errors=[]
        page.on('pageerror',lambda err:browser_errors.append(str(err)))
        page.set_default_timeout(12000)
        await page.goto(app.origin+'/#'+app.key)
        await page.wait_for_selector('#tabs button')
        assert not await page.is_visible('#endpoint')
        await page.click('#preferences')
        await page.click('#aliases summary')
        await page.wait_for_selector('#endpoint')
        await page.keyboard.press('Escape')
        await page.fill('#query','chatgpt')
        await page.click('#go')
        await page.wait_for_selector('text=Search complete')
        await page.wait_for_selector('text=5 unique offers')
        assert await page.locator('tbody tr').count()==5
        await page.click('#sort')
        assert await page.get_attribute('th.amount','aria-sort')=='descending'
        await page.click('#tabs [data-tab="With"]')
        assert await page.locator('tbody tr').count()==2
        await page.click('#tabs [data-tab="Without"]')
        assert await page.locator('tbody tr').count()==2
        await page.click('#tabs button:has-text("Review")')
        assert await page.locator('tbody tr').count()==1
        assert await page.locator('#decisions,#autoLuna,#guided').count()==0
        await page.fill('#span','1')
        await page.select_option('#unit','24')
        await page.click('#go')
        await page.wait_for_selector('text=6 unique offers')
        await page.wait_for_selector('#status:has-text("Search complete")')
        assert not await page.is_visible('#max')
        await page.click('#filterBtn')
        await page.fill('#max','3')
        await page.click('#doneFilters')
        assert await page.locator('tbody tr').count()==1
        await page.click('#tabs [data-tab="With"]')
        assert await page.locator('tbody tr').count()==1
        await page.click('.offerName')
        assert await page.is_visible('#facts')
        assert not await page.is_visible('#openOriginal')
        await page.keyboard.press('Escape')
        await page.click('#applied button')
        assert await page.locator('tbody tr').count()==3
        await page.click('#account')
        await page.click('#setup summary')
        await page.wait_for_selector('#phone')
        if app.os.environ.get('ACCUUP_TEST_CLASH')=='1' and not app.vault.exists():
            await page.click('#proxyBox summary')
            await page.click('#probe')
            await page.wait_for_selector('#proxyResult:has-text("Telegram reachable")',timeout=15000)
            assert await page.is_visible('#phone')
            print('Clash UI check passed')
        await page.reload()
        assert await page.input_value('#span')=='1' and await page.input_value('#unit')=='24'
        app.state.update(stage='ready',transport='web',channels={'5':'Bot','-1':'Group','-2':'Channel'},selected=[])
        await page.reload()
        await page.wait_for_selector('#channels input',state='attached',strict=False)
        if not await page.is_visible('#selectAll'): await page.click('#count')
        await page.fill('#findSource','bot')
        await page.click('#selectAll')
        assert await page.locator('#channels input:checked').count()==1
        await page.fill('#findSource','')
        await page.click('#selectAll')
        assert await page.locator('#channels input:checked').count()==3
        assert await page.locator('#selectAll').is_disabled()
        await page.click('#clear')
        assert await page.locator('#channels input:checked').count()==0
        await page.click('#selectAll')
        await page.click('#doneSources')
        await page.select_option('#deep','keyboard')
        assert 'message' in await page.inner_text('#deepHint')
        await page.check('#startBots')
        await page.click('#go')
        assert await page.is_visible('#confirmSearch')
        assert 'Bot (5)' in await page.inner_text('#botNames')
        assert '/start' in await page.inner_text('#botNotice')
        await page.click('#cancelSearch')
        assert app.state['selected']==[]
        def product(uid,title):
            row=dict(app.state['rows'][0])
            row.update(uid=uid,excerpt=title,link='https://web.telegram.org/k/#5',
                       bot=True,origin='Catalog',availability='Unverified',stock=None)
            return row
        rows=[product('pro','claude pro (verified) | 39 $'),product('ultra','claude ultra x20 (verified) | 330 $')]
        notices=app.catalog.StockNotices()
        notices.read('Товар Claude PRO (Verified) закончился',time.time())
        notices.apply(rows,rows[0]['link'])
        app.state.update(rows=rows)
        await page.reload()
        await page.wait_for_selector('tbody tr')
        assert await page.locator('tbody tr').count()==1
        assert 'ultra' in (await page.inner_text('tbody')).lower()
        await page.click('#filterBtn')
        await page.select_option('#availability','Sold out')
        await page.click('#doneFilters')
        assert await page.locator('tr.sold').count()==1
        assert 'claude pro' in (await page.inner_text('tbody')).lower()
        for width in (320,390,768,1366):
            await page.set_viewport_size(dict(width=width,height=800))
            assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert await page.is_visible('#filterBtn')
            assert await page.is_visible('#go')
        assert not browser_errors,browser_errors
        await b.close()
    await runner.cleanup()
    print('Browser passed')

if __name__=='__main__':
    asyncio.run(browser())
