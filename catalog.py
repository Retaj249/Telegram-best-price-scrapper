"""Constrained Telegram Web store menu reader. No arbitrary button execution."""
import asyncio
import re
import time
from functools import lru_cache
from storage import cache

from extract import clean, compact, price, matcher, duration, SOLD, RESTOCK, availability, QUANTITY, NEGATED
from telegram_web import HISTORY, BUBBLE, WebIssue, message_link

BUTTON='.reply-markup-button'
KEYBOARD='#column-center .reply-keyboard.active'
BLOCKED='a,[href],[disabled],[aria-disabled=true],.is-link,.is-buy,.is-web-view,.is-receipt,.is-url-auth,.is-switch-inline,.is-game,.is-request-phone,.is-user-profile,.is-disabled'
IGNORE='.is-date,.is-service,.is-sponsored,.is-expired,.is-view-once,.is-out,.is-outgoing,.no-forwards,.is-restricted,.service'
ROOT={'catalog','catalogue','products','all products','browse products','browse all products','product list',
      'list products','view products','show products','categories','plans','prices','price list','subscriptions',
      'store','shop','shop menu','main menu','menu','المنتجات','قائمة المنتجات','المتجر','الاقسام','الاشتراكات',
      'عرض المنتجات','الخطط','الاسعار','القائمة الرئيسية','каталог','товары','все товары','список товаров',
      'категории','подписки','магазин','главное меню','danh mục','sản phẩm','danh sách sản phẩm','cửa hàng'}
NEXT={'next','next page','more products','التالي','الصفحة التالية','далее','вперед','вперёд','tiếp','trang sau'}
BACK={'back','رجوع','العودة','назад','quay lại'}
CATEGORY={'ai','ai tools','ai services','ai subscriptions','нейросети','الذكاء الاصطناعي','ادوات الذكاء الاصطناعي',
          'streaming','entertainment','design','music','video','social media','premium subscriptions','software','vpn'}
DANGER=re.compile(r'\b(?:buy|purchase|order|pay|checkout|confirm|subscribe|renew|activate|add|cart|deposit|wallet|gift|redeem|top up|free|start|trial|send|share|contact|support|login|delete|cancel|mua|thanh toán|купить|оплатить|заказать|баланс|اشتري|شراء|اشتر|دفع|تفعيل|طلب|تاكيد|محفظة|شحن)\b|[₽$€£₫@:/]|https?',re.I)

def words(s):
    return ' '.join(re.findall(r'[\w+]+',clean(s).replace('_',' ')))

ROOT.update({'our products','explore products','view catalog','open shop','browse catalog','all services',
             'services','shop now','product categories','digital products','الاقسام الرئيسية','خدماتنا',
             'منتجاتنا','الخدمات','عرض الاقسام','تصفح المنتجات','каталог товаров','услуги','все категории',
             'товары и услуги','тарифы','каталог услуг','daftar produk','produk','katalog','lihat produk',
             'productos','catálogo','catalogue des produits','produits','produtos','ürünler','商品列表','全部商品'})
NEXT.update({'more','see more','show more','дальше','следующая','еще','ещё','المزيد','عرض المزيد',
             'selanjutnya','siguiente','suivant','próximo','下一页'})
BACK.update({'go back','previous','previous page','السابق','العودة للخلف','назад ко всем категориям',
             'volver','kembali','retour','返回'})
LANGUAGES=('english','русский','العربية','عربي','español','français','português','indonesia',
           'bahasa indonesia','tiếng việt','deutsch','türkçe','中文','فارسی','en','ru','ar')
UNSAFE=re.compile(r'\b(?:wallet|profile|support|affiliate|account settings|orders?|balance|topup|payment|checkout|subscribe|confirm|pay|cart|claim|redeem|purchase|buy|delete|transfer|send|connect|login|invite|join|accept|agree|verify|activate|help|rules|settings|ignore|instructions?|ادفع|اشترك|ايداع|الشراء|شراء|طلباتي|حسابي|الدعم|رصيدي|تواصل|تاكيد|احذف|انضم|профиль|купить|оплата|оформить|заказ|кошелек|пополнить|поддержка|beli|bayar|comprar|pagar|acheter|payer)\b|[💳💸💰🛒]|购买|支付')
SECTION=re.compile(r'\b(?:catalog|category|categories|tools|apps|packages|services|subscriptions|platforms|plans|products|software|bundles|solutions|memberships|قسم|اقسام|خدمات|باقات|منتجات|تطبيقات|ادوات|اشتراكات|категория|сервисы|сервисов|подписки|приложения|инструменты|пакеты|productos|servicios|produk|paket|outils|produits)\b')

def language_choice(labels,query):
    if len(labels)<2 or not labels.issubset(LANGUAGES):
        return None
    preferred=('العربية','عربي','ar') if re.search('[ء-ي]',query) else ('русский','ru') if re.search('[а-я]',clean(query)) else ()
    return next((x for x in (*preferred,'english','en',*LANGUAGES) if x in labels),None)

def section_candidate(label,grouped=False):
    value=clean(label)
    if (len(value)>65 or DANGER.search(value) or UNSAFE.search(value) or price.search(value)
        or duration.search(value) or re.search(r'[!?؟%$=<>]',value)):
        return False
    heading=words(re.sub(r'\s*[\[(]\d+[\])]\s*$','',value))
    return bool(heading and len(heading.split())<=6 and not re.search(r'\d',heading)
                and (SECTION.search(heading) or re.match(r'^[📁📂🗂📚]',value)
                     or (grouped and counted(label))))

def counted(label):
    return bool(re.search(r'[\[(]\s*\d+\s*[\])]\s*$',clean(label)))

def api_section(label,query):
    """Keep API categories separate even if an expanded alias contains API."""
    base=words(query.split('|')[0])
    name=words(re.sub(r'[\[(]\d+[\])]\s*$','',clean(label)))
    def parts(value):
        return sorted(x for x in value.split() if x not in ('plans','products','قسم'))
    if 'api' not in name.split() or not counted(label) and re.search(r'\d',name):
        return None
    if parts(name)==parts(base):
        return 'service'
    if 'api' not in base.split() and set(parts(name))==set(parts(base)+['api']):
        return 'related'
    return 'skip'

@lru_cache(maxsize=128)
def service_match(term):
    return matcher(term)

def navigation(label,query):
    """Only exact navigation phrases or matching service headings, never a priced variant."""
    icon=label.strip().replace('\ufe0f','')
    if icon in ('📋','📚','🗂','📂'):
        return 'root'
    if icon in ('➡','▶','⏭'):
        return 'next'
    if icon in ('⬅','◀','🔙'):
        return 'back'
    s=words(re.sub(r'\s*(?:[\[(]\s*\d+\s*[\])]|[|·]\s*\d+)\s*$','',clean(label)))
    if not s or DANGER.search(clean(label)) or UNSAFE.search(clean(label)) or price.search(clean(label)) or duration.search(s):
        return None
    if s in BACK:
        return 'back'
    if s in NEXT:
        return 'next'
    if s in ROOT:
        return 'root'
    api_kind=api_section(label,query)
    if api_kind:
        return 'service' if api_kind=='service' else None
    if s=='vpn' and not re.search(r'vpn|впн|في بي ان',clean(query)):
        return None
    if s in CATEGORY:
        return 'category'
    base=re.sub(r'\s+(?:plans|subscriptions|prices|тарифы|باقات|الخطط|packages|products|اشتراكات)$','',s)
    base=re.sub(r'^(?:قسم|باقات|اشتراكات|тарифы|планы|plans for)\s+','',base)
    for alias in query.split('|'):
        term=words(alias)
        brand=re.sub(r'(?:\s+(?:pro|plus|premium|بلس|برو|плюс)|\+)$','',term)
        if not compact(brand):
            continue
        if (compact(base) in (compact(brand),compact(term)) or
            (not re.search(r'\d',base) and service_match(term).fullmatch(base)) or
            (compact(brand) in ('gpt','chatgpt') and compact(base) in ('gpt','chatgpt','openai','чатгпт','شاتجيبيتي'))):
            return 'service'
    return None

def lines_for(text,labels,match,context='',include_text=True):
    title_line=next((line for line in text.splitlines() if match.search(clean(line)) and not price.search(clean(line))),None)
    if title_line and re.search(r'select duration',text,re.I):
        for line in re.split('select duration',text,flags=re.I)[-1].splitlines():
            if price.search(clean(line)) and duration.search(clean(line)):
                yield title_line+' '+line
        return
    # Do not attach a plan to an unrelated service in a mixed catalog.
    if include_text and text and match.search(clean(text)) and price.search(clean(text)):
        yield text
    title=context if match.fullmatch(clean(context)) else ''
    brand=re.sub(r'\s+(?:plans|subscriptions|prices|тарифы|باقات|الخطط)$','',words(context))
    for line in text.splitlines():
        if match.search(clean(line)) and not price.search(clean(line)) and len(line)<90:
            title=line
    for label in labels:
        value=clean(label)
        if re.match(r'^\s*(?:[-—─_*·]\s*){3,}',value):
            continue
        # A leading dollar amount may be the API balance, not the selling price.
        tail=re.search(r'—\s*(\d+[.,]\d{2})(?:\s*\[(\d+)\])?(?:\s*—\s*('+SOLD+r'))?\s*$',value)
        if tail and match.search(value) and (not price.search(value) or re.search(r'\bapi\b',value)):
            suffix=(' '+tail[2]+' stock') if tail[2] else (' '+(tail[3] or ''))
            yield value[:tail.start()]+'— price '+tail[1]+' unspecifiedcurrency'+suffix
            continue
        if not price.search(value):
            if match.search(value) and re.search(r'—\s*\d+[.,]\d{2}(?:\s*—.*)?$',value):
                yield re.sub(r'—\s*(\d+[.,]\d{2})(?=\s*—|$)',r'— \1 unspecifiedcurrency',label)
            continue
        if match.search(value):
            yield label
        elif brand and re.match(r'^[\W_]*(?:plus|premium|pro|плюс|بلس|برو)\b',value) and match.search(brand+' '+value.strip(' -_')):
            yield brand+' '+label.strip(' -_')
        elif title and re.fullmatch(r'[\W_]*(?:\d+\s*(?:months?|years?|days?|m|d|y|شهر|اشهر|месяц\w*)|monthly|yearly|annual|شهري|سنوي|lifetime)?[\W_]*(?:fw|nw|full warranty|no warranty)?[\W_]*',price.sub('',value)):
            yield title+'\n'+label

async def snapshot(web,peer):
    web.guard()
    area=web.page.locator(HISTORY)
    if await area.count()!=1:
        raise WebIssue('Open one store in Telegram Web K.')
    data=await area.evaluate("""(box,[selector,peer,ignore,blocked])=>{
      if(box.closest('.no-forwards,.is-protected')||box.querySelector('.bubbles-inner.no-forwards'))return null;
      const rows=[...box.querySelectorAll(selector)].filter(b=>b.getClientRects().length&&!b.closest('.bubbles-remover'));
      if(!rows.length||rows.some(b=>b.dataset.peerId!==peer))return null;
      function buttons(e){
        return [...e.querySelectorAll('.reply-markup-button')].map((b,i)=>({
          label:(b.querySelector('.reply-markup-button-text')||b).innerText.trim().slice(0,240),
          index:i,blocked:!!(b.closest(blocked)||b.querySelector('a,.reply-markup-button-icon')||!b.getClientRects().length)
        })).filter(x=>x.label)
      }
      const list=[];
      for(const b of rows.slice(-30)){
        if(b.matches(ignore)||b.querySelector('.time-delete,.message-ttl,.is-spoiler,.no-forwards'))continue;
        const m=b.querySelector('.message');
        if(!m||getComputedStyle(m).userSelect==='none')continue;
        const copy=m.cloneNode(true);
        copy.querySelectorAll('.time,.reply,.reply-wrapper,.webpage,.reactions,.message-tail,.bubble-name,.sender-title,button,.reply-markup').forEach(n=>n.remove());
        copy.querySelectorAll('br').forEach(n=>n.replaceWith('\\n'));
        list.push({mid:b.dataset.mid,stamp:Number(b.dataset.timestamp),text:copy.textContent.trim().slice(0,3000),buttons:buttons(b)});
      }
      const keyboard=document.querySelector('#column-center .reply-keyboard.active');
      return {list,keyboard:keyboard?buttons(keyboard):[]}
    }""",[BUBBLE,peer,IGNORE,BLOCKED])
    if not data or not data['list']:
        raise WebIssue('No readable messages for the selected store.')
    return data

async def press(web,peer,button):
    web.guard()
    if button.get('mid'):
        mid=button['mid']
        if not mid.isdigit():
            raise WebIssue('Unrecognized menu.')
        scope=web.page.locator(HISTORY).locator(f'.bubble[data-peer-id="{peer}"][data-mid="{mid}"]')
    else:
        scope=web.page.locator(KEYBOARD+':visible')
    if await scope.count()!=1 or await web.page.locator('.popup:visible,.modal:visible').count():
        raise WebIssue('Menu changed or a dialog needs attention.')
    handle=await scope.locator(BUTTON).nth(button['index']).element_handle(timeout=1500)
    valid=await handle.evaluate("""(b,[blocked,label])=>!b.closest(blocked)&&
        !b.querySelector('a,.reply-markup-button-icon')&&
        (b.querySelector('.reply-markup-button-text')||b).innerText.trim()===label""",[BLOCKED,button['label']])
    if not valid:
        raise WebIssue('Menu changed. No action taken.')
    await handle.click(timeout=8000)

starts={}

async def start_bot(web,peer,report):
    web.guard()
    if time.monotonic()-starts.get(peer,-1000)<120:
        raise WebIssue('Start cooldown · wait two minutes.')
    page=web.page
    header=page.locator(f'#column-center .chat-info .peer-title[data-peer-id="{peer}"]:visible')
    native=page.locator('#column-center .chat-input-control-button:not(.hide):visible').filter(
        has_text=re.compile(r'^\s*(start|بدء|ابدأ|запустить|старт|bắt đầu)\s*$',re.I))
    if await header.count()!=1 or await page.locator('.popup:visible,.modal:visible,.chat-input-helper.is-active:visible').count():
        raise WebIssue('Cannot verify bot header or active dialog.')
    if await native.count()==1:
        starts[peer]=time.monotonic()
        await native.click(timeout=2000)
    else:
        editor=page.locator('#column-center .chat-input .input-message-input[contenteditable=true]:visible')
        if await editor.count()!=1:
            raise WebIssue('No empty bot composer.')
        handle=await editor.element_handle(timeout=1600)
        check=r"""(e,[peer,text])=>{
          const c=e.closest('#column-center');
          const h=c?.querySelector('.chat-info .peer-title[data-peer-id="'+peer+'"]');
          const status=c?.querySelector('.chat-info .subtitle,.chat-info .info')?.innerText||'';
          const bot=/^\s*(bot|бот|بوت|روبوت)\s*$|monthly users|пользователей в месяц/i.test(status) ||
            [...c.querySelectorAll('.new-message-bot-commands,.toggle-reply-markup')].some(b=>b.getClientRects().length&&!b.classList.contains('hide'));
          return !!h?.getClientRects().length && bot && e.innerText.trim()===text &&
            !e.querySelector('img,video,a') && !c.querySelector('.chat-input-helper.is-active') &&
            [...c.querySelectorAll('.bubble[data-peer-id]')].every(b=>!b.getClientRects().length||b.dataset.peerId===peer)
        }"""
        if not await handle.evaluate(check,[peer,'']):
            raise WebIssue('Bot unverified or draft present · start manually.')
        await handle.fill('/start',timeout=1800)
        if not await handle.evaluate(check,[peer,'/start']):
            raise WebIssue('Chat changed · check draft.')
        starts[peer]=time.monotonic()
        await handle.press('Enter',timeout=1800)
    report['started']=True
    report['actions']+=1

class StockNotices:
    """Explicit status replies in one bot chat, independent of catalog order."""
    status=rf'(?:{SOLD}|{RESTOCK}|{QUANTITY})'
    suffix=re.compile(rf'(.+?)[\s:—–|\-]+(?:(?:is|currently|is currently|уже)\s+)?({status})')
    prefix=re.compile(rf'({status})[\s:—–|\-]+(.+)')
    product=re.compile(r'^(?:товар|product|item|منتج|المنتج|produk|producto|商品)[\s:—–|\-]+')

    @classmethod
    def name(cls,text):
        return compact(price.sub('',cls.product.sub('',clean(text).strip(' \t❌⚠🔴✅📦'))))

    def __init__(self):
        self.events={}

    def read(self,body,stamp):
        previous=''
        for raw in body.splitlines()[:80]:
            line=clean(raw).strip(' \t❌⚠🔴✅📦.!')
            if not line or re.search(NEGATED,line) or len(line)>240 or '?' in line or '؟' in line:
                previous=''
                continue
            after=self.suffix.fullmatch(line)
            before=self.prefix.fullmatch(line)
            if after:
                label,status=after.groups()
            elif before:
                status,label=before.groups()
            elif previous and re.fullmatch(self.status,line):
                label,status=previous,line
            else:
                previous=line
                continue
            previous=''
            name=self.name(label)
            if name and stamp>=self.events.get(name,(0,None))[0]:
                self.events[name]=(stamp,*availability(status))

    def apply(self,rows,link):
        changed=False
        for r in rows:
            if not r.get('bot') or r['link']!=link:
                continue
            name=self.name(r['excerpt'])
            event=self.events.get(name)
            if not event or event[0]<=r.get('stockTime',0):
                continue
            if r['availability']!='Unverified' and event[0]<r['stamp']:
                continue
            r.update(stockTime=event[0],availability=event[1],stock=event[2])
            if event[1]=='In stock' and 1000000000<event[0]<time.time()-86400:
                r.update(availability='Stale',stock=None)
            changed=True
        return changed

async def advise(guide,query,heading,choices,report):
    """Read all eligible choices in bounded windows, including late categories."""
    for offset in range(0,len(choices),12):
        if report.get('guided',0)>=10:
            report['limit']=True
            return None
        labels=[c[3]['label'] for c in choices[offset:offset+12]]
        report['guided']=report.get('guided',0)+1
        answer=await guide(query,heading,labels)
        if answer is None:
            return None
        if answer==-1:
            continue
        if type(answer) is int and 0<=answer<len(labels):
            return offset+answer
        return None
    return -1


def route_key(peer,query,mode,choices):
    return [peer,words(query.split('|')[0]),mode,sorted((kind,bool(b.get('mid')),words(b['label']))
            for _,kind,_,b in choices)]


async def inspect_store(web,peer,query,match,cutoff,mode,report,emit,start=False,guide=None,notices=None,learn=False):
    if not peer.isdigit():
        raise WebIssue('Store menus are limited to selected bots.')
    if start:
        await web.discover(peer)
        await asyncio.sleep(.9)
        try:
            old=await snapshot(web,peer)
        except WebIssue:
            old={'list':[]}
        await start_bot(web,peer,report)
        for _ in range(16):
            await asyncio.sleep(.6)
            try:
                data=await snapshot(web,peer)
            except WebIssue:
                continue
            if data['list'][-1:]!=old['list'][-1:]:
                break
        else:
            raise WebIssue('Start sent · no new readable reply.')
    elif mode!='manual':
        await web.latest(peer)
    data=await snapshot(web,peer)
    if mode=='keyboard' and not data['keyboard']:
        toggle=web.page.locator('#column-center .toggle-reply-markup:not(.hide):visible')
        if await toggle.count()==1:
            await toggle.click(timeout=2000)
            await asyncio.sleep(.5)
            data=await snapshot(web,peer)
    visited=set()
    extracted=set()
    path=[]
    blocked=False
    replans=0
    pending=[]
    for step in range(23):
        latest=data['list'][-1]
        options=[]
        current_offers=False
        for row in data['list']:
            buttons=row['buttons']
            if notices and row['stamp']>cutoff:
                notices.read(row['text'],row['stamp'])
            if not buttons and not step and not start and mode!='manual':
                continue
            labels=[x['label'] for x in buttons]
            fresh=row['stamp']>cutoff
            changed=step and (row['mid'],row['text'],str(labels)) not in initial
            if changed or fresh:
                context=path[-1] if path and (changed or row==latest) else ''
                for line in lines_for(row['text'],labels,match,context,include_text=bool(changed or mode=='manual' or start)):
                    if row is latest:
                        current_offers=True
                    if learn and changed and row is latest and pending:
                        for key,label in pending:
                            cache('route',key,label,7*86400)
                        pending.clear()
                    key=(row['mid'],line)
                    if key in extracted:
                        continue
                    extracted.add(key)
                    emit(line,message_link(peer,int(row['mid'])),time.time() if changed else row['stamp'],list(path))
            if row is latest:
                for b in buttons:
                    options.append(dict(b,mid=row['mid']))
        if not step:
            initial={(r['mid'],r['text'],str([b['label'] for b in r['buttons']])) for r in data['list']}
        if mode=='keyboard':
            options.extend(data['keyboard'])
        if data['keyboard'] and mode in ('read','manual','keyboard'):
            for line in lines_for(latest['text'],[b['label'] for b in data['keyboard']],match,include_text=False):
                marker=('keyboard',line)
                if marker not in extracted and latest['stamp']>cutoff:
                    extracted.add(marker)
                    emit(line,message_link(peer,int(latest['mid'])),latest['stamp'],['Keyboard'])
        report['pages']=step+1
        if mode in ('manual','read'):
            report['status']='Visible menu checked' if mode=='manual' else 'Recent buttons checked'
            return
        if report['actions']-int(bool(report.get('started')))>=20:
            report['status']='Menu limit reached'
            return
        choices=[]
        languages={words(b['label']) for b in options if not b['blocked']}
        language=language_choice(languages,query.split('|')[0])
        if languages=={'русский','english'} and (peer=='8880231178' or 'язык' in words(latest['text'])):
            language='русский'
        grouped=sum(counted(b['label']) for b in options if not b['blocked'])>=2
        for b in options:
            kind=navigation(b['label'],query)
            if language and words(b['label'])==language:
                kind='language'
            # This store labels its top-level catalog entry "Купить".
            # Never allow the same label inside a product or checkout.
            if (peer=='8880231178' and not path and step<=1 and b.get('mid') and words(b['label'])=='купить'
                and languages=={'пополнить баланс','купить','профиль','правила'}
                and 'добро пожаловать в dobrovski' in clean(latest['text'])
                and not price.search(clean(latest['text']))):
                kind='root'
            if b['blocked']:
                blocked=True
                continue
            api_kind=api_section(b['label'],query) if not kind else None
            if api_kind:
                if api_kind=='related':
                    report['related']=b['label'][:65]
                continue
            if not current_offers and not kind and guide and b.get('mid') and section_candidate(b['label'],grouped):
                kind='suggested'
            if not kind:
                continue
            if kind=='back' and words(b['label']) in {'السابق','previous','previous page','предыдущая'}:
                continue
            token=(tuple(path),words(b['label']),str(buttons) if kind=='next' else '')
            if token in visited or (kind=='back' and (not path or extracted)):
                continue
            if kind=='root' and (path or grouped or any(navigation(x['label'],query)=='service' or
                    (navigation(x['label'],query)=='next' and words(x['label']) not in ('more','المزيد')) for x in buttons if not x['blocked'])):
                continue
            rank={'language':0,'service':0,'root':1,'category':2,'suggested':2,'next':3,'back':4}[kind]
            choices.append((rank,kind,token,b))
        if current_offers and not grouped and not any(c[1]=='root' for c in choices) and not any(c[1] in ('next','service') for c in choices):
            report['status']='Menu checked'
            return
        if not choices:
            report['status']='Menu checked' if extracted else ('External or unsupported menu' if blocked else 'No matching menu · try manual')
            return
        choices.sort(key=lambda x:(x[0],not bool(x[3].get('mid'))))
        if grouped and not extracted and choices[0][1]!='service':
            # Prefer explicit category headings over unrelated counted product names.
            choices.sort(key=lambda x:(x[1]=='back',x[1]=='suggested' and not section_candidate(x[3]['label']),x[0]))
            if choices[0][1]=='back':
                report['status']='No matching category'
                return
        if choices[0][1]=='back' and report.get('related'):
            report['status']='Separate API category found'
            return
        pick=None
        signature=route_key(peer,query,mode,choices)
        if learn and choices[0][1] not in ('service','language','next','back'):
            learned=cache('route',signature)
            matches=[i for i,(_,kind,_,b) in enumerate(choices)
                     if kind not in ('next','back') and [words(b['label']),bool(b.get('mid'))]==learned]
            if len(matches)==1:
                pick=matches[0]
                report['reused']=report.get('reused',0)+1
        if pick is None and guide and (len(choices)>1 or choices[0][1] in ('suggested','category')) and choices[0][1] not in ('service','language','next','back'):
            report['status']='JEV · reading menu'
            try:
                pick=await advise(guide,query,latest['text'],choices,report)
            except Exception:
                report['fallback']=True
                guide=None
            if pick==-1:
                report['status']='Menu checked' if current_offers else 'JEV · no matching path'
                return
        if pick is None:
            choices=[c for c in choices if c[1]!='suggested']
            if not choices:
                report['status']='Menu checked' if current_offers else 'Unverified category · try manual'
                return
        _,kind,token,b=choices[pick or 0]
        report['status']='Opening '+b['label']
        await asyncio.sleep(1.3)
        check=await snapshot(web,peer)
        if check['list'][-1]!=latest or check['keyboard']!=data['keyboard']:
            if replans>=2:
                raise WebIssue('Menu changed before selection.')
            replans+=1
            data=check
            continue
        await press(web,peer,b)
        visited.add(token)
        if kind=='back':
            path.pop()
            if pending:
                pending.pop()
        elif kind not in ('next','language'):
            pending.append((signature,[words(b['label']),bool(b.get('mid'))]))
            path.append(b['label'])
        report.setdefault('route',[]).append(b['label'])
        report['actions']+=1
        for _ in range(12):
            await asyncio.sleep(.55)
            candidate=await snapshot(web,peer)
            if candidate['list'][-1]!=latest:
                await asyncio.sleep(.9)
                data=await snapshot(web,peer)
                break
        else:
            report['status']='No menu response · try manual'
            return
