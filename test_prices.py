import unittest
from extract import parse, matcher
import jev

class PriceTests(unittest.TestCase):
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
