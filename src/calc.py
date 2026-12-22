"""Numerical operations, with numeric parameters extracted from retrieved policy."""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import re
from .config import TODAY
D=Decimal
def money(x): return f"${D(x).quantize(D('.01'),rounding=ROUND_HALF_UP):,.2f}"
def datefmt(x): return x.strftime("%A, %B %d, %Y").replace(" 0"," ")
def when(s): return date.fromisoformat(s)
def end(s,days): return when(s)+timedelta(days=days)
def elapsed(s): return (TODAY-when(s)).days
def cents(x):return x.quantize(D(".01"),rounding=ROUND_HALF_UP)
def number(pattern,text):
    m=re.search(pattern,text,re.I|re.S)
    if not m: raise ValueError("Required policy parameter not found: "+pattern)
    return D(m.group(1).replace(",",""))
CATEGORIES={"sofas":"Sofas and armchairs","beds":"Beds","tables":"Tables","chairs":"Chairs","storage":"Storage","outdoor":"Outdoor furniture","mattresses":"Mattresses","lighting":"Lighting","decor":"Rugs and décor"}
class Rules:
    def __init__(self,chunks):self.p={x["section"]:x["text"] for x in chunks}
    def text(self,s):return self.p[s]
    def num(self,s,pattern):return number(pattern,self.text(s))
    def return_terms(self, category):
        row=re.search(r"(?mi)^\s*"+re.escape(CATEGORIES[category])+r"\s+(\d+)(?:\s*[- ]\s*night trial[^\n]*?|\s+days)\s+(None|\d+%)",self.text("5.1"))
        if not row: raise ValueError("Return table missing category: "+category)
        return int(row[1]),D(0) if row[2]=="None" else D(row[2].rstrip("%"))/100
    def pickup(self):return self.num("5.4",r"pickup fee of \$([\d,.]+)")
    def warranty(self,part):
        return int(self.num("7.1",re.escape(part)+r"\s+(\d+) years?"))
    def damage_days(self):return int(self.num("6.1",r"within (\d+) days"))
    def price_days(self):return int(self.num("2.2",r"within (\d+) days"))
    def trial_min(self):return int(self.num("5.5",r"at least (\d+) nights"))
    def trial_max(self):return int(self.num("5.5",r"(\d+)-night trial"))
    def cancel_pct(self):return self.num("8.2",r"deposit of (\d+)%")/100
    def reschedule_days(self):return int(self.num("3.3",r"at least (\d+) days"))
    def reschedule_fee(self):return self.num("3.3",r"rescheduling costs \$([\d,.]+)")
def subtotal(r):return D(r["unit_price"])*r["quantity"]
def refund(rows,rules):
    if not rows:raise ValueError("No items")
    lines=[]; total=D(0); pickup=D(0)
    for r in rows:
        days,rate=rules.return_terms(r["category"])
        if not r["delivered_date"]: 
            lines.append({"row":r,"reason":"not delivered","eligible":False});continue
        deadline=end(r["delivered_date"],days)
        reason="final sale" if r["clearance"] or r["made_to_order"] else "expired" if TODAY>deadline else "trial minimum not met" if r["category"]=="mattresses" and elapsed(r["delivered_date"])<rules.trial_min() else ""
        eligible=not reason
        if r["club_member"]:rate=D(0)
        fee=cents(subtotal(r)*rate) if eligible else D(0)
        if eligible:
            total+=subtotal(r)-fee
            if r["delivery_method"]=="white_glove":pickup=rules.pickup()
        lines.append({"row":r,"deadline":str(deadline),"eligible":eligible,"reason":reason,"restocking_rate":str(rate),"restocking":str(fee),"subtotal":str(subtotal(r))})
    return {"lines":lines,"pickup":str(pickup),"refund":str(max(D(0),total-pickup))}
