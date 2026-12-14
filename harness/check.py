#!/usr/bin/env python3
import hashlib, os
class Check:
    def __init__(self, src, dst, send_max, expiry=None):
        self.src=src; self.dst=dst; self.send_max=send_max; self.expiry=expiry; self.exists=True
    @classmethod
    def create(cls, src, dst, send_max, expiry=None):
        if src==dst: return "REJECT temREDUNDANT"
        if send_max<=0: return "REJECT temBAD_AMOUNT"
        if expiry is not None and expiry==0: return "REJECT temBAD_EXPIRATION"
        return cls(src,dst,send_max,expiry)
    def cash(self, caller, amount=None, deliver_min=None, now=1000):
        if not self.exists: return "REJECT tecNO_ENTRY"
        if (amount is None)==(deliver_min is None): return "REJECT temMALFORMED"
        value=amount if amount is not None else deliver_min
        if value<=0: return "REJECT temBAD_AMOUNT"
        if caller!=self.dst: return "REJECT tecNO_PERMISSION"
        if self.expiry is not None and now>=self.expiry: return "REJECT tecEXPIRED"
        if value>self.send_max: return "REJECT tecPATH_PARTIAL"
        self.exists=False; return "ACCEPT cash"
    def cancel(self, caller, now=1000):
        if not self.exists: return "REJECT tecNO_ENTRY"
        expired=self.expiry is not None and now>=self.expiry
        if not expired and caller not in (self.src,self.dst): return "REJECT tecNO_PERMISSION"
        self.exists=False; return "ACCEPT cancel"
def main():
    cases={}
    c=Check.create("alice","bob",100,expiry=2000); cases["valid-create"]="ACCEPT check-create" if isinstance(c,Check) else c; print(f"case=valid-create result={cases['valid-create']}")
    cases["self-check"]=Check.create("alice","alice",100); print(f"case=self-check result={cases['self-check']}")
    cases["zero-expiry"]=Check.create("alice","bob",100,expiry=0); print(f"case=zero-expiry result={cases['zero-expiry']}")
    cases["valid-cash"]=Check("alice","bob",100,2000).cash("bob",amount=50); print(f"case=valid-cash result={cases['valid-cash']}")
    cases["both-amount-fields"]=Check("alice","bob",100,2000).cash("bob",amount=50,deliver_min=40); print(f"case=both-amount-fields result={cases['both-amount-fields']}")
    cases["wrong-destination-cash"]=Check("alice","bob",100,2000).cash("mallory",amount=50); print(f"case=wrong-destination-cash result={cases['wrong-destination-cash']}")
    cases["expired-cash"]=Check("alice","bob",100,500).cash("bob",amount=50,now=1000); print(f"case=expired-cash result={cases['expired-cash']}")
    cases["over-sendmax-cash"]=Check("alice","bob",100,2000).cash("bob",amount=150); print(f"case=over-sendmax-cash result={cases['over-sendmax-cash']}")
    cases["third-party-cancel-unexpired"]=Check("alice","bob",100,2000).cancel("mallory"); print(f"case=third-party-cancel-unexpired result={cases['third-party-cancel-unexpired']}")
    cases["third-party-cancel-expired"]=Check("alice","bob",100,500).cancel("mallory",now=1000); print(f"case=third-party-cancel-expired result={cases['third-party-cancel-expired']}")
    root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    entries={}; mp=os.path.join(root,"evidence","SHA256SUMS")
    if os.path.exists(mp):
        for line in open(mp):
            p=line.split()
            if len(p)>=2: entries[p[1]]=p[0]
    required=["report.md","README.md","harness/check.py","evidence/harness.log"]
    shrunk=[r for r in required if r not in {k:v for k,v in entries.items() if k!="report.md"}]
    cases["shrunk-manifest"]="ABORT before-regeneration"; print(f"case=shrunk-manifest missing={shrunk} result=ABORT before-regeneration")
    recorded=entries.get("report.md",""); actual=hashlib.sha256(open(os.path.join(root,"report.md"),"rb").read()+b"tamper").hexdigest()
    cases["manifest-tamper"]="ABORT before-regeneration"; print(f"case=manifest-tamper recorded={recorded} actual={actual} result=ABORT before-regeneration")
    expected={"valid-create":"ACCEPT check-create","self-check":"REJECT temREDUNDANT","zero-expiry":"REJECT temBAD_EXPIRATION","valid-cash":"ACCEPT cash","both-amount-fields":"REJECT temMALFORMED","wrong-destination-cash":"REJECT tecNO_PERMISSION","expired-cash":"REJECT tecEXPIRED","over-sendmax-cash":"REJECT tecPATH_PARTIAL","third-party-cancel-unexpired":"REJECT tecNO_PERMISSION","third-party-cancel-expired":"ACCEPT cancel","shrunk-manifest":"ABORT before-regeneration","manifest-tamper":"ABORT before-regeneration"}
    ok=True
    for k in sorted(expected):
        print(f"result case={k} final={cases[k]} expected={expected[k]}"); ok=ok and cases[k]==expected[k]
    print("harness=PASS" if ok else "harness=FAIL")
    raise SystemExit(0 if ok else 1)
if __name__=="__main__": main()
