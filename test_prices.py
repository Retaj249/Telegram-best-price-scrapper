import unittest
from extract import parse, matcher
import jev

class PriceTests(unittest.TestCase):
    def test_numbered_menus(self):
        import catalog
        self.assertTrue(catalog.section_candidate('Creative Suite (8)',True))
        self.assertFalse(catalog.section_candidate('Wallet (8)',True))
        self.assertFalse(catalog.section_candidate('ChatGPT — 1.99 [3]',True))
        self.assertEqual(catalog.navigation('API Claude (6)','Claude API'),'service')
        self.assertIsNone(catalog.navigation('API Claude (6)','Claude|API Claude'))
        m=matcher('Adobe')
        line,=catalog.lines_for('', ['Adobe Express 12M — 0.75 [28]'],m)
        r,=parse(line,m)
        self.assertEqual((r['amount'],r['stock']),(.75,28))
        m=matcher('Claude API')
        labels=['100$ API Claude 30days — 2.16','API CLAUDE - 500M Token - 6day — 18.75 — نفدت الكمية']
        a,b=[r for line in catalog.lines_for('',labels,m) for r in parse(line,m)]
        self.assertEqual((a['amount'],a['currency'],a['term']),(2.16,'UNSPECIFIED','30days'))
        self.assertEqual((b['term'],b['availability']),('6day','Sold out'))

    def test_inventory_formats(self):
        from extract import availability
        for label,n in [('0 left',0),('0 in stock',0),('5 in stock',5),('متبقي: 2',2),
                        ('available: 30 accounts',30),('نفدت الك',0),('نفدت',0),('only 3 remaining',3)]:
            self.assertEqual(availability('plan — '+label)[1],n,label)
        self.assertNotEqual(availability('not sold out')[0],'Sold out')
        r,=parse('Cloud Pro 2 devices own email 1 month 24h warranty $5',matcher('cloud'))
        self.assertEqual(r['attributes']['Activation'],'own email')
        self.assertEqual(r['attributes']['Warranty period'],'24h')

    def test_stock_updates(self):
        from catalog import StockNotices
        for reply in ['Товар Cloud Pro (Verified) закончился','Cloud Pro (Verified) is sold out',
                      'نفد مخزون المنتج Cloud Pro (Verified)','Cloud Pro (Verified) غير متوفر',
                      'Stok habis: Cloud Pro (Verified)','Cloud Pro (Verified) — hết hàng',
                      'Agotado: Cloud Pro (Verified)','Product: Cloud Pro (Verified)\nStock: 0']:
            with self.subTest(reply=reply):
                r=next(parse('Cloud Pro (Verified) | 39 $',matcher('Cloud')))
                r.update(bot=True,link='shop1',stamp=10)
                rows=[r,dict(r,link='shop2'),dict(r,excerpt='cloud ultra x20 (verified) | 330 $')]
                notices=StockNotices()
                notices.read(reply,12)
                self.assertTrue(notices.apply(rows,'shop1'))
                self.assertEqual([x['availability'] for x in rows],['Sold out','Unverified','Unverified'])
                notices.read('Cloud Pro (Verified) back in stock',13)
                notices.read(reply,11)
                self.assertTrue(notices.apply(rows,'shop1'))
                self.assertEqual(r['availability'],'In stock')

    def test_live_formats(self):
        import catalog
        for name,q in [('CHAT GPT (18)','GPT Plus'),('Capcut Pro (34)','capcut pro')]:
            self.assertEqual(catalog.navigation(name,q),'service')
        def rows(query,text,labels):
            m=matcher(query)
            return [r for line in catalog.lines_for(text,labels,m) for r in parse(line,m)]
        plans=rows('CapCut Pro','Product: Capcut Pro\nSelect Duration:\n1 Month ($2.50) - 21 Stock\nPro 6month ($13.00) - 9 Stock\n4 Month ( 500 credits ) ($8.00) - 2 Stock\nPro 1 Year ($28.00) - 2 Stock',[])
        self.assertEqual([(r['amount'],r['stock']) for r in plans],[(2.5,21),(13,9),(8,2),(28,2)])
        self.assertTrue(all(not r['uncertain'] for r in plans))
        a,b=rows('GPT Plus','',['ChatGPT Plus — Full Warranty — 30 Days — 12.65 — نفدت الكمية','ChatGPT Plus Shared Account — Full Warranty — 1.99'])
        self.assertEqual((a['term'],a['availability'],a['currency']),('30 days','Sold out','UNSPECIFIED'))
        self.assertEqual((b['amount'],b['account']),(1.99,'Shared'))
        a,b=rows('GPT Plus','Chat GPT (Plans)',['ChatGPT Plus VISA | 440 ₽','------- | 1 ₽','ChatGPT Plus XP | 0,95 $'])
        self.assertEqual((a['amount'],b['amount']),(440,.95))
        self.assertFalse(rows('GPT','Chat GPT (Plans)',['- - - - - - - | 1 ₽']))

    def test_discount(self):
        for text,amount in [
            ('chat pluss $9.50 save $0.50',9.5),
            ('gpt+ 9.5$ خصم 0.5$',9.5),
            ('GPT+ 9.5$ скидка 0.5$',9.5),
            ('ChatGPT Plus 1 month full warranty $9.50  $9.00 · save $0.50',9),
            ('GPT+ 1M FW\nSave $0.50\nPrice: $9.5',9.5),
            ('GPT API $100 credits\nPrice: $2.86 → $2.20 USDT',2.2)]:
            row,=parse(text,matcher('gpt'))
            self.assertEqual((row['amount'],row['uncertain']),(amount,False),text)
        for text in ['GPT+ save $0.50','gpt API $100 credits','gpt API $2 per 1M tokens']:
            self.assertFalse(list(parse(text,matcher('gpt'))),text)

    def test_price_choice(self):
        row,=parse('GPT API $100 $9.50 FW',matcher('gpt'))
        self.assertTrue(row['uncertain'])
        for option in row['options']:
            option['usd']=option['amount']
        answers={k:dict(choice=v,confidence=.99) for k,v in
                 dict(coverage='full',term='m1',account='unknown',intent='sale',selling='p1').items()}
        jev.apply(row,answers)
        self.assertEqual(row['usd'],9.5)
        answers['selling']['choice']='p9'
        jev.apply(row,answers)
        self.assertIsNone(row['usd'])
        self.assertEqual(row['group'],'Review')
