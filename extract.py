import re
import unicodedata as ud

def clean(s):
    s = ud.normalize('NFKC', s).casefold().translate(str.maketrans('أإآى٫٬','اااي.,'))
    return ''.join(str(ud.decimal(c)) if c.isdecimal() else c for c in s
                   if ud.category(c) not in ('Mn','Cf') and c!='ـ')

services = [
    'chatgpt plus|chat gpt+|gpt plus|gpt+|شات جي بي تي بلس|شات جي بي تي +|شات جبت بلس|чатгпт плюс|чат gpt плюс',
    'netflix|نتفليكس|نتفلكس|нетфликс|нетфлікс|نت فلايكس',
    'snapchat plus|snap+|snapchat+|snap plus|سناب بلس|سناب شات بلس|سناب+|снапчат плюс',
    'canva pro|канва про|كانفا برو|كانڤا برو',
    'youtube premium|yt premium|يوتيوب بريميوم|ютуб премиум',
    'spotify premium|سبوتيفاي بريميوم|спотифай премиум',
    'gpt|chatgpt|شات جي بي تي|شات جبت|جي بي تي|شات جي بي تي|تشات جي بي تي|شات جيبيتي|чатгпт|чат gpt|гпт|чат джи пи ти|джи пи ти|чат жпт|чатгпт|チャットジーピーティー|챗지피티'
]
services[0]+='|chat pluss|chat plus|chatgpt pluss|gpt pluss|'+'|'.join(base+suffix for base in
    ('чатгпт','чат gpt','чат джи пи ти','гпт','جي بي تي','شات جي بي تي','chatgpt','gpt')
    for suffix in (' плюс',' plus','+',' بلس'))
def compact(s):
    return re.sub(r'[^\w+]|_', '',clean(s))

def matcher(query):
    aliases=query.split('|')
    for alias in aliases.copy():
        parts=clean(alias).split()
        if len(parts)>1 and 'api' in (parts[0],parts[-1]):
            aliases.append(' '.join(parts[1:]+['api'] if parts[0]=='api' else ['api']+parts[:-1]))
    keys = [compact(q) for q in aliases if compact(q)]
    if not keys:
        raise ValueError('Enter a service name')
    if set(keys).intersection(map(compact,services[-1].split('|'))):
        keys.extend(map(compact,services[0].split('|')))
    for group in services:
        variants = list(map(compact,group.split('|')))
        if set(keys).intersection(variants):
            keys.extend(variants)
    return re.compile('|'.join(r'(?<![^\W\d_])'+r'[\s_.-]*'.join(map(re.escape,k))+r'(?![^\W\d_])'
                               for k in sorted(set(keys),key=len,reverse=True)))

symbols = {'usd':'us\\$|\\$|دولار|долл(?:аров)?','eur':'€|يورو|евро','rub':'₽|руб(?:лей|ля)?|р\\.',
           'gbp':'£','jod':'دينار اردني|د\\.?ا\\.?|jd','sar':'ر\\.?س\\.?|ريال سعودي|ريال سعودى',
           'aed':'درهم اماراتي|د\\.?ا\\.?م','egp':'جنيه مصري|ج\\.?م\\.?','inr':'₹',
           'try':'₺|tl','uah':'₴|грн','usdt':'تتر','iqd':'دينار عراقي','kwd':'دينار كويتي',
           'vnd':'đ|₫','unknown':'دينار|جنيه|درهم|ريال|تومان'}
codes = 'cad aud nzd brl cny jpy omr qar bhd mad dzd tnd syp lbp yer pkr bdt idr kzt uzs pln gel mxn ngn kes php zar'.split()
symbols['unspecified']='unspecifiedcurrency'
currency = {key:re.compile('(?:'+key+'|'+value+')') for key,value in symbols.items()}
currency.update({k:re.compile(k) for k in codes})
unit = r'(?<![^\W\d_])(?:'+'|'.join(x.pattern for x in currency.values())+r')(?![^\W\d_])'
amount = r'(?<![\d.,])\d{1,9}(?:[.,]\d{1,3})*(?!\d)'
price = re.compile(fr'({amount})\s*({unit})|({unit})\s*({amount})')
duration = re.compile(r'\b(?:\d+\s*(?:months?|mos?|m(?!\s*(?:tokens?|credits?|requests?|calls?)\b)|years?|yrs?|y|days?|d|weeks?|w|اشهر|شهور|شهر|ايام|يوم|سنة|سنوات|اسابيع|месяц(?:а|ев)?|мес|дней|дня|год[а]?|лет|meses|mois|ay)|شهري[ا]?|شهرين|شهر|سنه|سنة|سنوي[ا]?|اسبوع|monthly|annual(?:ly)?|yearly|lifetime|месяц|год|навсегда|mensual|anual)\b')
negative = r'بدون\s*(?:اي\s*)?ضمان|بلا ضمان|غير مضمون|لا يوجد ضمان|لا ضمان|ضمان\s*[:\-]?\s*(?:لا يوجد|لا\b|بدون)|no\s*(?:warranty|guarantee)|without (?:a )?(?:warranty|guarantee)|(?:warranty|guarantee)\s*[:\-]?\s*(?:none|no\b|not included)|без гарантии|нет гарантии|гарантии нет|sin garantia|sans garantie'
positive = r'ضمان|مضمون|warranty|guarantee|гаранти\w*|garantia|garantie'
types = {'Shared':'shared|مشترك|общий|compartida','Family':'family|عائلي|семейн','Private':'private|personal|خاص|شخصي|личн|individual','Your account':'your account|حسابك|на ваш','Profile':'profile|بروفايل|профиль','Full account':'full account|حساب كامل|полный аккаунт'}
full = r'(?<!\w)(?:f[\s.-]*w|full[\s_-]*warr?antl?y|full[\s_-]*guarantee|полная гарантия|ضمان كامل)(?!\w)'
negative = (r'(?:no|without|بدون|без)\s*'+full+r'|'+full+r'\s*[:=-]?\s*(?:no\b|none\b|غير متوفر)|'+negative)
full = r'\bbhf\b|'+full
negative = r'\b(?:nw|kbh|non[ -]warranty|khong bao hanh)\b|'+negative
positive = full+'|'+positive+r'|\bbh\b|\bbao hanh\b|\bw\d{1,3}[dmh]\b|\b\d{1,3}dw\b'
types.update({'Slot':r'\bslot\b','Activation link':r'\blinks?\b'})
types['Private']+=r'|rieng tu|ca nhan'

stock=re.compile(r'^[\W_]*(?:(?:current |total )?(?:stocks?|available|added|restocked|server|time|th[eê]m)\s*[:：+]?\s*[\d+]|available plans|available now|[-─━]{3,})')
receipt=re.compile(r'\b(?:purchase (?:completed|confirmed)|order (?:confirmed|completed)|balance deposit|amount credited|payment received|top up balance|giveaway)\b')

def prepare(line):
    line=clean(line)
    for a,b in [('tháng','thang'),('ngày','ngay'),('năm','nam'),('giá','gia'),('thêm','them'),
                ('riêng tư','rieng tu'),('cá nhân','ca nhan'),('bảo hành','bao hanh'),('không','khong')]:
        line=line.replace(a,b)
    line=re.sub(r'(\d+)\s*thang\b',r'\1 months',line)
    line=re.sub(r'(\d+)\s*ngay\b',r'\1 days',line)
    line=re.sub(r'(\d+)\s*nam\b',r'\1 years',line)
    line=re.sub(r'(\d+)(?:k)\s*(vnd|đ|₫)',r'\g<1>000 \2',line)
    line=re.sub(r'(\d)\s+(\d{3})(?=\s*(?:₽|руб|р\.))',r'\1\2',line)
    line=re.sub(r'\$\s*([\d.,]+)\s*(usdt|usd)\b',r'\1 \2',line)
    line=re.sub(r'(\d+)\s*bulan\b',r'\1 months',line)
    return line

def details(line):
    neg = re.search(negative,line)
    pos = re.search(positive,re.sub(negative,'',line))
    status = 'Review' if bool(neg)==bool(pos) or re.search(r'\?|؟|optional|maybe|حسب|غير محدد|❌|unknown|not guaranteed|غير شامل|اختياري|при условии',line) else ('Without' if neg else 'With')
    warranty = (neg or pos)
    info = 'Unspecified'
    if warranty:
        info=re.split(r'\b(?:price|gia|them|added|current stock)\b|\|',price.sub('',line[warranty.start():]))[0]
        info=re.sub(r'[\W_]+$','',info)[:70]
        prefix=re.search(r'(?:full|limited|مدي الحياة|\d+[- ]*(?:hours?|days?|months?|يوم|ايام|дней))\s*$',line[:warranty.start()])
        if prefix and (not prefix[0][0].isdigit() or duration.search(line[:prefix.start()])) and not re.search(r'\d',info) and not neg:
            info=prefix[0]+info
        short=re.fullmatch(r'(?:w|bh\s*)(\d+)([hdm])|(\d+)dw',info)
        if short:
            info='Warranty '+(short[1] or short[3])+' '+{'d':'days','h':'hours','m':'months'}[short[2] or 'd']
    if status=='With' and re.search(full,line):
        info='Full warranty · '+info
    term = duration.search(line[:warranty.start()] if warranty else line)
    if not term and warranty and re.search(full,line):
        term=duration.search(line[warranty.end():])
    account = next((k for k,v in types.items() if re.search(v,line)),'Unspecified')
    return status,info,term[0] if term else 'Unspecified',account

api=re.compile(r'\b(?:api|credits?|tokens?|رصيد|кредит\w*)\b')
sale=re.compile(r'(?:\b(?:price|now|cost|only|for|pay|gia|السعر|بسعر|الان|مقابل|цена|за)|بعد الخصم|after discount|→|->|➡)[\W_]*$')

def role(line,p):
    before,after=line[:p.start()],line[p.end():]
    if re.match(r'\s*(?:→|->|➡)',after):
        return 'old'
    if sale.search(before):
        return 'sale'
    if re.search(r'(?:save|saving[s]?|discount|coupon|cashback|خصم|وفر|توفير|скидка|экономия)(?:\s+of)?[\W_]*$',before) or re.match(r'\s*(?:off\b|(?:discount\b|خصم\b|скидки)(?![\W_]*\d))',after):
        return 'discount'
    if re.search(r'(?:was|old price|before|original|بدل|قبل الخصم|было)[\W_]*$',before):
        return 'old'
    if re.search(r'(?:balance|credits?|value|رصيد|баланс)[\s:=]*$',before) or re.match(r'\s*(?:(?:api\s+)?credits?\b|balance|رصيد|баланс)',after):
        return 'credit'
    if re.match(r'\s*(?:/|per\s+)(?:\d+\s*[mk]?\s*)?(?:tokens?|requests?|calls?|mtok|1m\b)',after):
        return 'usage'
    return 'candidate'

SOLD=(r'نفدت(?: ال(?:ك(?:م(?:ي)?)?)?)?[… .]*$|نفدت الكم(?:ية|ي?[… .]*$)|نف[دذ](?:ت)? (?:كمية|الكمية|المخزون|مخزون|المنتج)|غير متو[اف]+ر(?: حاليا)?|'
      r'out of stock|sold out|no stock|stock depleted|закончился|закончилась|закончились|нет в наличии|распродано|'
      r'หมดสต็อก|hết hàng|het hang|stok habis|habis terjual|agotado|sin stock|esgotado|rupture de stock|售罄|已售完|缺货')
RESTOCK=r'متوفر مجددا|عاد للمخزون|عاد للتوفر|back in stock|restocked|снова в наличии|есть в наличии|kembali tersedia|còn hàng|disponible de nuevo|补货完成'

QUANTITY=r'(?:\d+\s+(?:in stock|stock|left|available|pcs? left|remaining)\b|(?:current stock|total stock|stock|available(?: stock)?|المخزون|المتوفر|متبقي|остаток|в наличии|stok)\s*[:=]\s*\d+\b)'
NEGATED=r'\b(?:not|never|no longer)\s+(?:sold out|out of stock)\b'
def availability(text):
    if re.search(NEGATED,text):
        return 'Unverified',None
    if re.search(SOLD,text) or re.search(r'\b(?:not available|нет на складе|nicht verfügbar|indisponible)\b',text):
        return 'Sold out',0
    m=re.search(r'(?<![\w.,$])'+QUANTITY,text)
    if m:
        n=int(re.search(r'\d+',m[0])[0])
        return ('In stock' if n else 'Sold out'),n
    return ('In stock',None) if re.search(RESTOCK,text) else ('Unverified',None)

def parse(body,match):
    lines = [prepare(x.strip()) for x in body[:10000].splitlines() if x.strip()]
    if receipt.search(' '.join(lines[:3])):
        return
    active = False
    heading = ''
    product = ''
    sold=False
    for i,line in enumerate(lines):
        if 'currently out of stock' in line:
            sold=True
            continue
        if 'back in stock' in line:
            sold=False
        if re.match(r'^[\W_]*(?:was|old price|previous price)\b',line):
            continue
        if stock.match(line) and not price.search(line) and not match.search(line):
            continue
        if re.search(r'\b(?:wtb|looking for|want to buy|need to buy|شراء مطلوب|مطلوب|ابحث عن|بدي اشتري|куплю|ищу)\b',line):
            active=False
            continue
        hit = match.search(line)
        amounts=list(price.finditer(line))
        classified=[(p,role(line,p)) for p in amounts]
        prices=[p for p,k in classified if k in ('candidate','sale')]
        if len(prices)>1 and any(k=='sale' for _,k in classified) and len(duration.findall(line))<2:
            prices=[p for p,k in classified if k=='sale']
        if amounts and not prices and not hit:
            if active:
                heading=(heading+' '+line)[-350:]
            continue
        if hit:
            active = True
            heading = line if not prices else ''
            product=heading
            if not prices:
                continue
        elif not active:
            continue
        elif not prices:
            if duration.search(line) or re.search(positive,line) or any(re.search(v,line) for v in types.values()):
                if duration.search(line) and not re.search(positive,line) and not re.search(r'^\W*plan\b',line):
                    heading=product
                heading=(heading+' '+line)[-350:]
            else:
                active = False
            continue
        elif not re.match(r'^[\W_]*(?:usd|eur|rub|price|now|added|gia|pro\s+\d|السعر|цена|monthly|yearly|شهر|سنة|سنوي|خاص|مشترك|\d|[$€₽])',line):
            active = False
            continue
        savings=[p for p,k in classified if k=='discount']
        if len(prices)==2 and len(savings)==1 and len(duration.findall(line))<2:
            nums=prices+savings
            if len({p[2] or p[3] for p in nums})==1 and all(re.fullmatch(r'\d+(?:[.,]\d{1,2})?',p[1] or p[4]) for p in nums):
                old,new,saved=[round(float((p[1] or p[4]).replace(',','.'))*100) for p in nums]
                if old>new>0 and old-new==saved:
                    prices=prices[1:]
        ambiguous=len(prices)>1 and len(duration.findall(line))<2
        for j,p in enumerate(prices):
            if ambiguous and j:
                break
            start = prices[j-1].end() if j else 0
            stop = prices[j+1].start() if j+1<len(prices) else len(line)
            if hit and j and hit.start()<start and re.search(r'[^\W\d_]{3}',duration.sub('',line[start:p.start()])):
                continue
            if hit and hit.start()>=p.end() and len(prices)>1 and not ambiguous:
                continue
            context = line if len(prices)==1 or ambiguous else line[start:p.end()]
            if not hit and heading:
                context=heading+' '+context
            if len(prices)==1 and i+1<len(lines) and re.match(r'^[\W_]*(?:'+negative+'|'+positive+r')',lines[i+1]) and not price.search(lines[i+1]):
                context+=' '+lines[i+1]
            if i+1<len(lines) and re.match(r'^\W*(?:save|discount|خصم|скидка)\b',lines[i+1]):
                context+=' '+lines[i+1]
            is_api=bool(api.search(re.sub(r'\(\s*\d+\s+credits?\s*\)','',context)))
            uncertain=ambiguous or (is_api and role(line,p)!='sale')
            candidates=prices if ambiguous else [p]
            for row in make_offer(context,candidates,uncertain,is_api):
                evidence=context
                if i+1<len(lines) and re.match(r'^[\W_]*'+QUANTITY,lines[i+1]) and not price.search(lines[i+1]):
                    evidence+=' '+lines[i+1]
                row['availability'],row['stock']=availability('out of stock' if sold else evidence)
                row['attributes']=attributes(context)
                yield row

def attributes(text):
    fields={}
    patterns={
        'Activation':r'\b(?:own email|your email|your own email|seller email|cdk|activation link|على ايميلك|بريدك|на вашу почту)\b',
        'Role':r'\b(?:owner|admin|member|seat|slot|مالك|عضو)\b',
        'Devices':r'\b\d+(?:\s*(?:-|to)\s*\d+)?\s*(?:devices?|اجهزة|устройств\w*)\b',
        'Warranty period':r'\b\d+\s*(?:hours?|days?|months?|[hdm]|ساعة|ايام|дней)\s*(?=warranty|guarantee|ضمان|гарант)',
        'Quota':r'\b\d+(?:[.,]\d+)?\s*[kmb]?\s*(?:tokens?|credits?|requests?)\b',
        'Minimum order':r'\b(?:moq|minimum order|الحد الادني)\s*[:=]?\s*\d+',
        'Region':r'\b(?:region|country|المنطقة)\s*:\s*\w+',
        'Delivery':r'\b(?:fresh account|existing account|new account|حساب جديد)\b',
        'Discount':r'(?:save|discount|خصم|скидка)\s*[:=]?\s*[$€₽]?\s*\d+(?:[.,]\d+)?%?'}
    for field,pattern in patterns.items():
        m=re.search(pattern,text)
        if m:
            fields[field]=m[0].strip()
    face=re.search(r'(\d+(?:[.,]\d+)?\s*\$|\$\s*\d+(?:[.,]\d+)?)\s+api\b',text)
    if face and 'unspecifiedcurrency' in text[face.end():]:
        fields['API balance']=face[1]
    return fields

def make_offer(context,candidates,uncertain,is_api):
        options=[]
        for p in candidates:
            raw = p[1] or p[4]
            token = p[2] or p[3]
            code = next(k.upper() for k,v in currency.items() if v.fullmatch(token))
            if code=='UNKNOWN':
                code=token
            raw=re.sub(r'[.,](?=\d{3}(?:[.,]|$))','',raw) if code not in ('JOD','KWD','BHD','OMR') else raw
            try:
                value=float(raw.replace(',','.'))
            except ValueError:
                continue
            if value<=0:
                continue
            options.append(dict(amount=value,currency=code,price_text=p[0].replace(' unspecifiedcurrency','')))
        if options:
            context=context.replace(' unspecifiedcurrency','')
            group,warranty,term,account=details(context)
            yield dict(**options[0],options=options,uncertain=uncertain,product='API / credits' if is_api else 'Service',
                       group='Review' if uncertain else group,warranty=warranty,term=term,account=account,
                       from_price=bool(re.search(r'\b(?:price from|starting at|from|от|يبدا من)\b',context)),excerpt=context[:450])
