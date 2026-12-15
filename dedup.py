"""Conservative, streamed deduplication of parsed offers."""
import re
from extract import clean, compact, price, duration, matcher, services, full

generic = matcher('gpt')
plus = matcher(services[0].split('|')[0])
tier = re.compile(r'(?<!\w)(pro|team|business|enterprise|go|plus|بلس|برو|плюс|про)(?!\w)')
months = re.compile(r'(\d+)?\s*(?:months?|mos?|m|monthly|شهر|شهريا?|اشهر|شهور|мес|месяц(?:а|ев)?)')

def normalize_period(m):
    value=m[0]
    month=months.fullmatch(value)
    if month:
        return (month[1] or '1')+'month'
    if value in ('yearly','annual','annually','سنة','سنوي','год','1 year'):
        return '12month'
    return compact(value)

def identity(body,row,match):
    text=clean(row['excerpt'])
    text=re.sub(r'^\W*\+?\d+\s+(?:accounts?|codes?) added for\s*','',text)
    text=re.sub(r'\b(?:price|السعر|цена)\s*:\s*(?=[$€₽£\d])','',text)
    text=re.sub(r'\b(?:added|current stock|them)\s*:\s*\+?[\d,.]+','',text)
    text=re.sub(r'\b\d+\s+(?:accounts?|in stock|items?)\b','',text)
    text=re.sub(r'\b(?:current stock|available|stock|остаток|المخزون)\s*[:=]\s*\d+\b','',text)
    text=re.sub(full,'fullwarranty',text)
    text=price.sub(lambda p: ' amount ' if p[0]==row.get('price_text') else p[0],text)
    text=duration.sub(normalize_period,text)
    # Preserve paid plan differences even if the user supplies broad aliases.
    text=plus.sub('chatgptplus',text)
    text=generic.sub('chatgpt',text)
    if not ('chatgpt' in text or tier.search(text)):
        text=match.sub('service',text)
    words=re.findall(r'[\w+]+',text.replace('_',' '))
    return (tuple(sorted(words)),row['amount'],row['currency'],
            duration.sub(normalize_period,row['term']),row['account'],row['group'])

def keep_newest(seen,rows,body,row,match):
    key=identity(body,row,match)
    link=row.get('link') or ''
    source=link if row.get('bot') else link.rpartition('/')[0]
    key=(source or row.get('channel'),key)
    previous=seen.get(key)
    if previous:
        if previous['stamp']>=row['stamp']:
            return False
        rows.remove(previous)
    seen[key]=row
    rows.append(row)
    return previous is None
