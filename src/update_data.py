"""抓 madeyexz/louisa-wifi 的門市資料，合併 data/overrides.json，寫成 data/stores.json。

overrides 規則：lat/lng 只在來源缺座標時補上；passwords 一律以 overrides 為準。
"""
import json, os, sys, urllib.request
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "https://raw.githubusercontent.com/madeyexz/louisa-wifi/main/data/stores.json"

def merge(stores, over):
    seen = set()
    for s in stores:
        o = over.get(s["name"], {}); seen.add(s["name"])
        if not s["lat"] and "lat" in o: s["lat"], s["lng"] = o["lat"], o["lng"]
        # 帶區碼 0 的完整號碼排第一
        s["passwords"] = o.get("passwords") or sorted(s["passwords"], key=lambda p: p[0] != "0")
    for n in over.keys() - seen: print("warning: override not in source:", n)
    return stores

def check(stores):
    assert isinstance(stores, list) and len(stores) >= 400, "too few stores"
    keys = ["name", "address", "phone", "lat", "lng", "passwords"]   # 捷徑用正規表示式讀，順序不能變
    for s in stores:
        assert list(s) == keys, "format changed: %s" % list(s)
        assert '"' not in s["name"] and ";" not in s["name"], s["name"]
        assert all(p.isdigit() for p in s["passwords"]), s["name"]
    assert sum(bool(s["lat"] and s["passwords"]) for s in stores) >= 400, "too few usable stores"

if __name__ == "__main__":
    raw = open(sys.argv[1], "rb").read() if len(sys.argv) > 1 else urllib.request.urlopen(URL, timeout=30).read()
    stores = json.loads(raw); check(stores)
    stores = merge(stores, json.load(open(H + "/data/overrides.json"))); check(stores)
    with open(H + "/data/stores.json", "w") as f: f.write(json.dumps(stores, ensure_ascii=False, indent=1) + "\n")
    print(len(stores), "stores,", sum(bool(s["lat"] and s["passwords"]) for s in stores), "usable")
