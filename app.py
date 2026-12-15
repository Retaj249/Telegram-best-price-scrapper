import asyncio, json, os, secrets, time, webbrowser
from pathlib import Path
from datetime import datetime, timezone
from storage import WINDOWS, home, protect, reveal
from aiohttp import web, ClientSession, ClientTimeout
from telethon import TelegramClient, errors, types, functions, utils
from telethon.sessions import StringSession
from extract import matcher, parse
import luna
import jev
import clash
import catalog
from telegram_web import WebClient, WebIssue, MissingSource, BrowserError, message_link
from dedup import keep_newest

root=Path(__file__).parent
vault=home/'account.bin'
luna_path=home/'luna.bin'
port=17462 if WINDOWS else 17464
origin=f'http://127.0.0.1:{port}'
key=secrets.token_urlsafe(32)
state=dict(stage='setup',channels={},selected=[],busy=False,progress=0,total=0,
           status='Ready',rows=[],duplicates=0,skipped=0,fx='',error='',mode='',luna=luna_path.exists())
client=None
browser=WebClient(home/'TelegramWeb')
state.update(transport='api',partial=[],revision=0,menus=[],desktop=not WINDOWS,proxyHost=clash.HOST)
sources={}
job=None
lock=asyncio.Lock()
phone=''
wait_until=0
rates={'USD':1}
last_rate=0

def has_jev():
    try:
        cfg=luna.settings(luna_path)
        return cfg['endpoint']=='https://openrouter.ai/api/v1/chat/completions' and cfg['key'].startswith('sk-or-')
    except Exception:
        return False
state['jev']=has_jev()
proxy_file=home/'clash-port.txt'
try:
    state['proxyPort']=clash.proxy(int(proxy_file.read_text()))['port']
except (OSError,ValueError):
    state['proxyPort']=7897
state['proxyStatus']=''

def save():
    data=json.dumps([client.api_id,client.api_hash,client.session.save(),state['selected']]).encode()
    temp=vault.with_suffix('.tmp')
    temp.write_bytes(protect(data))
    temp.replace(vault)

async def connect(api,secret,session=''):
    global client
    if client:
        await client.disconnect()
    client=TelegramClient(StringSession(session),int(api),secret,receive_updates=False,
                          proxy=clash.proxy(state['proxyPort']),timeout=10,
                          flood_sleep_threshold=0,request_retries=1,connection_retries=2)
    try:
        await asyncio.wait_for(client.connect(),timeout=30)
    except (OSError,asyncio.TimeoutError) as exc:
        await client.disconnect()
        raise ConnectionError('Clash') from exc

async def discover():
    state.update(stage='ready',status='Discovering channels…')
    save()
    found={}
    labels={}
    folders=await client(functions.messages.GetDialogFiltersRequest())
    digital=set()
    for f in folders.filters:
        if getattr(getattr(f,'title',None),'text','').strip().casefold()=='digital':
            digital.update(utils.get_peer_id(p) for p in f.include_peers+f.pinned_peers)
            digital.difference_update(utils.get_peer_id(p) for p in getattr(f,'exclude_peers',[]))
    async for dialog in client.iter_dialogs():
        c=dialog.entity
        inside=dialog.id in digital
        if isinstance(c,types.Channel) and (c.broadcast or (inside and c.megagroup)) and not (c.left or c.noforwards or c.restricted):
            k=str(c.id)
            kind='Channel' if c.broadcast else 'Group'
        elif inside and isinstance(c,types.User) and c.bot and c.username and not (c.deleted or c.restricted):
            k='bot-'+str(c.id)
            kind='Bot'
        else:
            continue
        found[k]=c
        labels[k]=('Digital · ' if inside else '')+kind+' · '+dialog.name
    sources.clear()
    sources.update(found)
    state.update(channels=dict(sorted(labels.items(),key=lambda pair:not pair[1].startswith('Digital · '))),
                 selected=[k for k in state['selected'] if k in found],status='Ready')
    save()

async def exchange():
    global rates,last_rate
    if time.time()-last_rate<21600:
        return
    try:
        async with ClientSession(timeout=ClientTimeout(total=7)) as session:
            async with session.get('https://open.er-api.com/v6/latest/USD') as response:
                data=await response.json()
                assert data['result']=='success'
                rates=data['rates']
                last_rate=time.time()
                state['fx']=data['time_last_update_utc'][:16]
            try:
                async with session.get('https://api.coinbase.com/v2/prices/USDT-USD/spot') as response:
                    spot=float((await response.json())['data']['amount'])
                    if spot>0:
                        rates['USDT']=1/spot
                        state['fx']+=' · USDT via Coinbase'
            except Exception:
                pass
    except Exception:
        state['fx']='Offline · '+(state['fx'] if last_rate else 'USD only')

def recent(stamp,now,hours):
    return now-hours*3600<stamp<=now

def add(body,name,link,stamp,seen,now,hours,match,bot=False,menu=None):
    if not recent(stamp,now,hours):
        return
    for row in parse(body,match):
        if (menu is not None and 'api' in catalog.words(row['excerpt']).split()
                and not {'api','tokens','token','credits','رصيد'}.intersection(catalog.words(state.get('query','')).split())):
            continue
        for option in row['options']:
            rate=rates.get(option['currency'])
            option['usd']=option['amount']/rate if rate else None
        row.update(channel=name,link=link,stamp=stamp,usd=None if row['uncertain'] else row['options'][0]['usd'],bot=bot)
        row.update(origin='Catalog' if menu is not None else 'Ad',route=menu or [])
        if row['availability']=='In stock' and now-stamp>86400:
            row.update(availability='Stale',stock=None,stockTime=stamp)
        row.update(uid=secrets.token_hex(12))
        jev.normalize(row)
        if not keep_newest(seen,state['rows'],body,row,match):
            state['duplicates']+=1

samples=[
 ('Orbit Deals','ChatGPT Plus • $5.99 • Private • 1 month • Full warranty',0.3),
 ('Pixel Market','شات جي بي تي بلس ٣ أشهر ٩٫٥ دينار أردني خاص ضمان كامل',1.2),
 ('Nord Store','Чат Джи Пи Ти плюс 1 месяц 390 ₽ общий без гарантии',2),
 ('Cloud Club','GPT+ 1 month $3.50 shared',4),
 ('Nova Digital','ChatGPT Plus $8 monthly personal no warranty',7),
 ('Orbit Deals','GPT+ 5.99 USD Private monthly FW',9),
 ('Daylight','ChatGPT Plus $2 monthly warranty',15),
 ('Nova Digital','Netflix 1 month 4 USD profile warranty',1),
 ('Pixel Market','سناب بلس ٣ شهور ١٢ ريال سعودي بدون ضمان',2),
 ('Cloud Club','Canva Pro $9 yearly',3)]
async def web_sources():
    found=await browser.discover()
    sources.clear()
    sources.update(found)
    state.update(stage='ready',transport='web',channels={
        k:('Digital · Channel/group · ' if int(k)<0 else 'Digital · Verify store bot · ')+v
        for k,v in found.items()},selected=[k for k in state['selected'] if k in found],status='Telegram Web · Digital ready')

WEB_PARALLELISM=4

async def parallel(selected,visit):
    queue=iter(selected)
    async def consume(worker):
        for peer in queue:
            await visit(worker,peer)
            state['progress']+=1
            await asyncio.sleep(1)
    async def extra():
        worker=WebClient(None)
        try:
            try:
                worker.page=await browser.context.new_page()
                worker.page.set_default_timeout(6000)
                from telegram_web import WEB
                await worker.page.goto(WEB,wait_until='domcontentloaded',timeout=15000)
                await worker.page.locator('#column-left .chatlist-chat:visible').first.wait_for(timeout=9000)
                worker.guard()
            except (BrowserError,WebIssue):
                return
            await consume(worker)
        finally:
            if worker.page and not worker.page.is_closed():
                await worker.page.close()
    async with asyncio.TaskGroup() as tasks:
        tasks.create_task(consume(browser))
        for _ in range(1,min(WEB_PARALLELISM,len(selected))):
            tasks.create_task(extra())

async def search(query,hours,demo,selected,deep='off',start=False,guided=False):
    now=time.time()
    seen={}
    match=matcher(query)
    await exchange()
    if demo:
        for i,(name,body,age) in enumerate(samples,1):
            add(body,name,None,now-age*3600,seen,now,hours,match)
            state.update(progress=i)
            await asyncio.sleep(.045)
    elif state['transport']=='web':
        retry=[]
        async def visit(worker,peer,final=False):
            name=sources[peer]
            state.update(status='Telegram Web · '+name)
            captured=set()
            notices=web_stock(peer,now,hours) if peer.isdigit() else catalog.StockNotices()
            def menu_buttons(body,labels,link,stamp):
                for line in catalog.lines_for(body,labels,match,include_text=False):
                    captured.add((line,stamp))
                    add(line,name,link,stamp,seen,now,hours,match,True,[])
            if deep!='manual':
                try:
                    async for body,link,stamp in worker.read(peer,now-hours*3600,menu_buttons if deep!='off' else None):
                        if peer.isdigit():
                            notices.read(body,stamp)
                        add(body,name,link,stamp,seen,now,hours,match,int(peer)>0)
                except MissingSource as exc:
                    # No menu or message action has occurred yet. Retry only discovery failures.
                    if not final:
                        retry.append(peer)
                    else:
                        state['skipped']+=1
                        state['partial'].append(name+' · '+str(exc))
                    return
                except (WebIssue,BrowserError) as exc:
                    state['skipped']+=1
                    state['partial'].append(name+' · '+(str(exc) if isinstance(exc,WebIssue) else 'Telegram Web did not respond'))
            if deep!='off' and peer.isdigit():
                state.update(status='Catalog · '+name)
                report=dict(name=name,pages=0,actions=0,status='Checking menu…')
                state['menus'].append(report)
                def emit(body,link,stamp,path):
                    if (body,stamp) in captured:
                        return
                    add(body,name,link,stamp,seen,time.time(),hours,match,True,path)
                try:
                    async def guide(q,heading,labels):
                        return await jev.navigate(luna_path,q,heading,labels)
                    await catalog.inspect_store(worker,peer,query,match,now-hours*3600,deep,report,emit,start,guide if guided else None,notices,learn=True)
                except (WebIssue,BrowserError) as exc:
                    report['status']=str(exc) if isinstance(exc,WebIssue) else 'Menu unavailable · try manual'
                    state['partial'].append(name+' · '+report['status'])
                report['offers']=sum(r['origin']=='Catalog' and r['channel']==name for r in state['rows'])
            if peer.isdigit():
                notices.apply(state['rows'],message_link(peer,0))
        await parallel(selected,visit)
        state['progress']-=len(retry)
        for peer in retry:
            await visit(browser,peer,final=True)
            state['progress']+=1
    else:
        for i,k in enumerate(selected,1):
            c=sources[k]
            bot=k.startswith('bot-')
            notices=catalog.StockNotices()
            name=utils.get_display_name(c) if bot else c.title
            state.update(status='Searching '+name)
            try:
                fresh=await client.get_entity(c)
                if fresh.restricted or (bot and (not fresh.bot or fresh.deleted or not fresh.username)) or (not bot and (fresh.left or fresh.noforwards or not (fresh.broadcast or fresh.megagroup))):
                    state['skipped']+=1
                else:
                    path=fresh.username or 'c/'+k
                    async for msg in client.iter_messages(fresh,wait_time=1.2):
                        stamp=msg.date.timestamp()
                        if stamp<=now-hours*3600:
                            break
                        if msg.raw_text and not (msg.noforwards or msg.ttl_period or msg.restriction_reason or getattr(msg,'out',False)):
                            link=f'https://t.me/{path}' if bot else f'https://t.me/{path}/{msg.id}'
                            if bot:
                                notices.read(msg.raw_text,stamp)
                            add(msg.raw_text,name,link,stamp,seen,now,hours,match,bot)
                    if bot:
                        notices.apply(state['rows'],f'https://t.me/{path}')
            except (errors.ChannelPrivateError,errors.ChannelInvalidError,errors.ChatAdminRequiredError):
                state['skipped']+=1
            state.update(progress=i)
            await asyncio.sleep(1)
    state.update(status='Partial results' if state.get('partial') else 'Search complete')

async def review_search(args):
    # Start checking offers while the remaining sources are loading.
    finished=asyncio.Event()
    async def collect():
        try:
            await search(*args)
        finally:
            finished.set()
    async def review():
        while True:
            complete=finished.is_set()
            rows=[]
            for r in state['rows']:
                if 'analysisSource' in r:
                    continue
                if (not r['uncertain'] and r.get('product')=='Service' and r.get('group') in ('With','Without')
                        and r.get('term','Unspecified')!='Unspecified' and r.get('account','Unspecified')!='Unspecified'
                        and r.get('usd') is not None and len(r['options'])==1 and not r.get('from_price')
                        and r.get('availability')=='In stock'):
                    r['analysisSource']='Local'
                else:
                    rows.append(r)
            if rows:
                rows.sort(key=lambda r:not r['uncertain'])
                try:
                    def progress(n):
                        if finished.is_set():
                            state['status']=f'JEV · {n}/{len(rows)}'
                    await jev.classify(luna_path,rows,progress)
                except Exception:
                    for r in rows:
                        r.setdefault('analysisSource','Local fallback')
                for r in rows:
                    r.setdefault('analysisSource','JEV')
            if complete:
                return
            try:
                await asyncio.wait_for(finished.wait(),.4)
            except TimeoutError:
                pass
    task=asyncio.create_task(review())
    try:
        await collect()
        await task
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)
    rows=state['rows']
    if rows:
        cached=sum(r.get('analysisSource')=='Cache' for r in rows)
        failed=sum(r.get('analysisSource')=='Local fallback' for r in rows)
        if state['status'].startswith('JEV ·'):
            state['status']='Partial results' if state.get('partial') else 'Search complete'
        local=sum(r.get('analysisSource')=='Local' for r in rows)
        state['status']+=f' · JEV {len(rows)-failed-local-cached} live'
        if local:
            state['status']+=f' · {local} local'
        if cached:
            state['status']+=f' · {cached} cached'
        if failed:
            state['status']+=f' · {failed} local extraction fallback'


async def run(action,d):
    global phone,wait_until
    try:
        if action=='web-open' and state['stage'] in ('setup','web-login'):
            if d.get('port')!=state['proxyPort']:
                raise WebIssue('Test and save the changed Clash port first.')
            state.update(status='Opening Telegram Web…',stage='web-login',transport='web')
            await browser.open(state['proxyPort'])
            state.update(status='Sign in inside the Telegram Web window')
            for _ in range(180):
                if await browser.signed_in():
                    state.update(status='Reading Digital source names…')
                    await web_sources()
                    break
                await asyncio.sleep(1)
            else:
                raise WebIssue('Finish sign-in in Edge and click Open Telegram Web again.')
        elif action=='web-close' and state['transport']=='web':
            stock_history.clear()
            await browser.close()
            sources.clear()
            state.update(stage='setup',transport='api',channels={},selected=[],rows=[],partial=[],menus=[],status='Web window closed · session retained',mode='')
        elif action=='proxy-test':
            state['proxyStatus']=''
            target=clash.proxy(d['port'])['port']
            if state['stage']!='setup' and target!=state['proxyPort']:
                raise ValueError()
            try:
                await clash.check(target)
            except Exception as exc:
                raise ConnectionError('Clash') from exc
            proxy_file.write_text(str(target))
            state.update(proxyPort=target,proxyStatus=f'Telegram reachable via Clash · {target} saved')
            if vault.exists() and state['stage']=='setup':
                await run('restore',{})
        elif action=='restore':
            api,secret,sess,selected=json.loads(reveal(vault.read_bytes()))
            await connect(api,secret,sess)
            if await client.is_user_authorized():
                state.update(selected=selected)
                await discover()
            else:
                state.update(stage='setup',status='Sign in again')
        elif action=='reset' and state['stage'] in ('code','password'):
            await client.disconnect()
            phone=''
            state.update(stage='setup',status='Ready')
        elif action=='send':
            if d.get('port')!=state['proxyPort']:
                state['error']='Test and save the changed Clash port first.'
                return
            phone=d['phone'].strip()
            if not phone.startswith('+') or not phone[1:].isdigit() or len(d['hash'].strip())!=32:
                raise ValueError()
            await connect(int(d['api']),d['hash'].strip())
            await client.send_code_request(phone)
            state.update(stage='code',status='Code requested')
        elif action in ('code','password'):
            try:
                if action=='code':
                    await client.sign_in(phone,code=d['value'].strip())
                else:
                    await client.sign_in(password=d['value'])
                phone=''
                await discover()
            except errors.SessionPasswordNeededError:
                state.update(stage='password',status='Two-step verification')
        elif action=='refresh':
            if state['transport']=='web':
                await web_sources()
            else:
                await discover()
        elif action=='logout':
            if client and client.is_connected() and not await client.log_out():
                raise RuntimeError("Sign-out failed")
            vault.unlink(missing_ok=True)
            sources.clear()
            phone=''
            state.update(stage='setup',channels={},selected=[],rows=[],status='Disconnected',mode='')
        elif action=='search':
            demo=d.get('demo') is True
            selected=list(dict.fromkeys(d.get('selected',[])))
            deep=d.get('deep','off')
            start=d.get('startBots') is True
            authorized=(not demo and d.get('authorized') is True and
                        d.get('approvedSources')==selected and has_jev())
            guided=authorized and deep in ('browse','keyboard')
            if start or guided:
                if deep not in ('browse','keyboard') or d.get('approvedBots')!=[k for k in selected if k.isdigit()]:
                    raise WebIssue('Confirm selected bots first.')
            if deep not in ('off','read','browse','keyboard','manual'):
                raise ValueError()
            if deep!='off' and (demo or state['transport']!='web' or not any(k.isdigit() for k in selected)):
                raise WebIssue('Select at least one verified store bot in Telegram Web.')
            if deep=='manual' and len(selected)!=1:
                raise WebIssue('For manual mode select just the currently open store bot.')
            if deep in ('browse','keyboard') and d.get('permission')!=deep:
                raise WebIssue('Confirm bot menu navigation before starting.')
            hours=float(d['hours'])
            query=d['query'].strip()
            if not 0<hours<=8760 or not 0<len(query)<=150:
                raise ValueError()
            matcher(query)
            if not demo:
                if state['stage']!='ready' or not selected or not set(selected)<=sources.keys():
                    raise ValueError()
                state.update(selected=selected)
                if state['transport']=='api':
                    save()
            state.update(rows=[],menus=[],progress=0,total=len(samples) if demo else len(selected),
                         mode='Sample' if demo else ('Telegram Web' if state['transport']=='web' else 'Telegram'),duplicates=0,skipped=0,partial=[],
                         query=query,hours=hours,status='Checking rates…',expansion='')
            if not demo and luna_path.exists():
                state.update(status='Asking Luna for service aliases…')
                try:
                    base=query.split('|')[0].strip()
                    extra=await luna.suggest(luna_path,base)
                    extra=luna.compatible(base,extra)
                    query='|'.join([query,*extra])
                    state.update(expansion='Luna · '+(', '.join(extra) or 'No extra aliases'))
                except Exception:
                    state.update(expansion='Luna unavailable · local aliases used')
                state.update(status='Checking rates…')
            args=(query,hours,demo,selected,deep,start,guided)
            if authorized:
                await review_search(args)
            else:
                await search(*args)
    except asyncio.CancelledError:
        if action=='web-open':
            await browser.close()
            state.update(stage='setup',transport='api',status='Web window closed')
        else:
            state.update(status='Stopped · partial results')
    except WebIssue as exc:
        state.update(status='Telegram Web',error=str(exc))
    except BrowserError:
        state.update(status='Telegram Web',error='Check Edge, Clash and the Digital tab in Telegram Web K. Reopen Web and retry.')
    except errors.FloodWaitError as e:
        wait_until=time.time()+e.seconds
        state.update(error=f'Telegram requested a pause of {e.seconds} seconds. Retry afterward.',status='Paused')
    except ConnectionError:
        state.update(error='Telegram connection failed. Check Clash Verge and its SOCKS or Mixed port, then test again.',proxyStatus='')
    except Exception as e:
        state.update(error='Check the fields and authorized channels.' if isinstance(e,ValueError)
                     else type(e).__name__+' · Check your connection or sign-in and retry.', status='Incomplete')
    finally:
        state['busy']=False
        state['action']=''

watchers={}
stock_history={}

def web_stock(peer,now,hours):
    # Telegram sometimes replaces the stock reply with the catalog on Back.
    notices=stock_history.setdefault(peer,catalog.StockNotices())
    notices.events={k:v for k,v in notices.events.items() if recent(v[0],now,hours)}
    return notices

async def observe_stock(page,link,rows,hours):
    """Follow only the opened bot's visible replies, without pressing buttons."""
    worker=WebClient(None)
    worker.page=page
    peer=link.split('#')[-1]
    notices=web_stock(peer,time.time(),hours)
    for _ in range(45):
        await asyncio.sleep(2)
        if page.is_closed() or state['rows'] is not rows:
            return
        try:
            data=await catalog.snapshot(worker,peer)
        except (WebIssue,BrowserError):
            return
        for item in data['list']:
            if recent(item['stamp'],time.time(),hours):
                notices.read(item['text'],item['stamp'])
        if notices.apply(rows,link):
            state['revision']+=1

async def handler(req):
    global job
    if req.host!=origin[7:]:
        raise web.HTTPForbidden()
    headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer',
             'Content-Security-Policy':"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'"}
    if not WINDOWS and req.method=='GET':
        from desktop import handle
        response=await handle(req,root,origin,headers)
        if response is not None:
            return response
    if req.method=='GET' and req.path in ('/','/ui.js','/style.css'):
        return web.FileResponse(root/(req.path[1:] or 'index.html'),headers=headers)
    if req.method!='POST' or req.headers.get('Origin')!=origin or not secrets.compare_digest(req.headers.get('X-Key',''),key):
        raise web.HTTPForbidden()
    action=req.path[1:]
    if not WINDOWS and action=='display-ticket':
        from desktop import ticket
        return web.json_response({'ticket':ticket()},headers=headers)
    if action=='open-offer':
        uid=(await req.json()).get('uid')
        row=next((r for r in state['rows'] if r['uid']==uid and r.get('link')),None)
        if not row:
            return web.json_response({'error':'Offer expired. Refresh the results.'},status=404,headers=headers)
        if lock.locked() or state.get('action') in ('web-close','web-open','logout'):
            return web.json_response({'error':'Telegram is busy. Try again shortly.'},status=409,headers=headers)
        try:
            async with lock:
                viewer=await asyncio.wait_for(browser.show_offer(row['link'],state['proxyPort']),timeout=36)
                link=row['link']
                if row.get('bot') and link.startswith('https://web.telegram.org/k/#') and link.split('#')[-1].isdigit():
                    if link in watchers:
                        watchers[link].cancel()
                    watchers[link]=asyncio.create_task(observe_stock(viewer,link,state['rows'],state['hours']))
            return web.json_response({'ok':True},headers=headers)
        except (WebIssue,BrowserError,asyncio.TimeoutError) as exc:
            reason=str(exc) if isinstance(exc,WebIssue) else 'Cannot open Telegram Web. Check Clash and try again.'
            return web.json_response({'error':reason},status=502,headers=headers)
    if action=='activity':
        return web.json_response({'revision':state['revision']},headers=headers)
    if action in ('luna-save','luna-clear','luna-suggest'):
        try:
            d=await req.json()
            if action=='luna-save':
                luna.configure(luna_path,d['endpoint'],d['model'],d['key'])
            elif action=='luna-clear':
                luna_path.unlink(missing_ok=True)
                luna.cache.clear()
            else:
                return web.json_response({'aliases':await luna.suggest(luna_path,d['query'])},headers=headers)
            state['luna']=luna_path.exists()
            state['jev']=has_jev()
            return web.json_response({'configured':state['luna'],'jev':state['jev']},headers=headers)
        except Exception:
            return web.json_response({'error':'Check HTTPS endpoint, model, key and service name. Local matching is available.'},status=400,headers=headers)
    if action=='exit':
        asyncio.get_running_loop().call_later(.3,shutdown)
    elif action=='stop' and state.get('action') in ('search','web-open') and job:
        job.cancel()
    elif action!='state' and not state['busy']:
        d=await req.json()
        if time.time()<wait_until and action!='proxy-test' and not (action=='search' and d.get('demo')):
            state['error']=f'Please wait {int(wait_until-time.time())+1}s.'
        else:
            state.update(busy=True,error='',action=action)
            state['revision']+=1
            job=asyncio.create_task(run(action,d))
    return web.json_response(state,headers=headers)

def shutdown():
    raise web.GracefulExit()

async def start(app):
    global job
    if vault.exists():
        state.update(busy=True,status='Connecting…',action='restore')
        job=asyncio.create_task(run('restore',{}))

async def close(app):
    for watcher in watchers.values():
        watcher.cancel()
    await asyncio.gather(*watchers.values(),return_exceptions=True)
    if job and not job.done():
        job.cancel()
        await job
    await browser.close()
    if client:
        await client.disconnect()

def main():
    import sys
    if WINDOWS:
        import ctypes
        mutex=ctypes.windll.kernel32.CreateMutexW(None,False,'Local\\AccuUpPriceFinder')
        if ctypes.windll.kernel32.GetLastError()==183:
            webbrowser.open(reveal((home/'launch.bin').read_bytes()).decode())
            return
    app=web.Application(client_max_size=131072)
    app.router.add_route('*','/{tail:.*}',handler)
    app.on_startup.append(start)
    app.on_cleanup.append(close)
    def launch(_):
        url=origin+'/#'+key
        if WINDOWS:
            (home/'launch.bin').write_bytes(protect(url.encode()))
            webbrowser.open(url+('&web' if '--web' in sys.argv and not vault.exists() else ''))
        else:
            Path('/tmp/accuup-url').write_text(url+'\n')
            print('Dashboard ready. Use docker compose exec -T app cat /tmp/accuup-url')
    web.run_app(app,host='127.0.0.1' if WINDOWS else '0.0.0.0',port=port,access_log=None,print=launch)

if __name__=='__main__':
    main()
