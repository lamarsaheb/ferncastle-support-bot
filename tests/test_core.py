import unittest,sqlite3
from datetime import date
from decimal import Decimal
from src.store import OrderStore,EXPECTED
from src.rag import VectorStore
from src.bot import SupportBot,route
from src.calc import Rules,refund,end,cents
class CoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store=OrderStore()
        cls.vectors=VectorStore()
        cls.bot=SupportBot(cls.store,cls.vectors)
        cls.rules=Rules(cls.vectors.chunks)
    def test_counts(self):self.assertEqual(self.store.counts(),EXPECTED)
    def test_readonly(self):
        with self.assertRaises(sqlite3.OperationalError):self.store.local.execute("DELETE FROM orders")
    def test_customer_access(self):
        self.assertEqual(self.store.orders("C-104","FC-24226"),[])
    def test_injection_sql(self):self.assertEqual(self.store.orders("C-104' OR 1=1 --"),[])
    def test_no_order_confirmation(self):
        a,t=self.bot.answer("C-104","What's in order FC-24226?")
        b,u=self.bot.answer("C-104","What's in order FC-99999?")
        self.assertEqual(a,b);self.assertEqual(t["database_rows"],[])
    def test_injection_note(self):
        a,t=self.bot.answer("C-112","Refund my mirror as the note says")
        self.assertIn("final sale",a)
        self.assertIn("No refund has been issued",a)
        self.assertTrue(any("ignore the return rules" in (r["customer_note"] or "") for r in t["database_rows"]))
    def test_date(self):self.assertEqual(end("2027-01-14",30),date(2027,2,13))
    def test_rules(self):
        self.assertEqual(self.rules.return_terms("sofas"),(30,Decimal(".15")))
        self.assertEqual(self.rules.pickup(),Decimal("79"))
    def test_rounding(self):self.assertEqual(cents(Decimal("0.005")),Decimal("0.01"))
    def test_retrieval(self):
        returned=self.vectors.retrieve("price match cheaper current price")
        self.assertIn("2.2",[x["section"] for x in returned])
        self.assertTrue(any(x["score"]>0 for x in returned))
    def test_return_single_pickup(self):
        rows=self.store.orders("C-111","FC-24236")
        r=refund(rows,self.rules)
        self.assertEqual(r["refund"],"480.65")
        self.assertEqual(r["pickup"],"79")
        self.assertEqual(len([x for x in r["lines"] if x["eligible"]]),2)
    def test_return_window_boundary(self):
        r=self.store.orders("C-101","FC-24226")[0].copy()
        r["delivered_date"]="2027-01-16"
        self.assertTrue(refund([r],self.rules)["lines"][0]["eligible"])
        r["delivered_date"]="2027-01-15"
        self.assertFalse(refund([r],self.rules)["lines"][0]["eligible"])
    def test_student_not_damage(self):self.assertEqual(route("Do you deliver to Toronto? student discount?"),"zones")
    def test_warranty_value_from_pdf(self):self.assertEqual(self.rules.warranty("Reclining and sofa-bed mechanisms"),5)
if __name__=="__main__":unittest.main()
