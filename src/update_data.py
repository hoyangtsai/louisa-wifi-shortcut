"""抓 madeyexz/louisa-wifi 的門市資料，合併 data/ 裡的 overrides、place_ids、google_ids 和 coord_fixes，寫成 data/stores.json。

overrides 規則：lat/lng 只在來源缺座標時補上；passwords 一律以 overrides 為準。
place_ids：門市名稱對應的 Apple 地圖編號，沒有的門市就不加 place_id。
closed：已經歇業但來源還列著的門市，直接從清單拿掉。
google_ids：門市名稱對應的 Google 地圖編號，沒有的門市就不加 google_id。
coord_fixes：[來源的錯誤座標, 修正後的座標]。多數是來源經度固定偏西 0.002189 度，少數是個別標錯。
"""
import json, os, re, sys, urllib.request
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "https://raw.githubusercontent.com/madeyexz/louisa-wifi/main/data/stores.json"

def merge(stores, over, places, fixes={}, google={}):
    seen = set()
    for i, s in enumerate(stores):
        o = over.get(s["name"], {}); seen.add(s["name"])
        if not s["lat"] and "lat" in o: s["lat"], s["lng"] = o["lat"], o["lng"]
        wrong, right = fixes.get(s["name"], (None, None))
        if wrong == [s["lat"], s["lng"]]: s["lat"], s["lng"] = right   # 來源改過座標就不套用
        # 帶區碼 0 的完整號碼排第一
        s["passwords"] = o.get("passwords") or sorted(s["passwords"], key=lambda p: p[0] != "0")
        ids = {k: m[s["name"]] for k, m in (("google_id", google), ("place_id", places)) if s["name"] in m}
        if ids: stores[i] = {**{k: s[k] for k in ("name", "address", "phone")}, **ids, **{k: s[k] for k in ("lat", "lng", "passwords")}}
    for n in over.keys() - seen: print("warning: override not in source:", n)
    for n in (places.keys() | google.keys()) - {s["name"] for s in stores}: print("warning: map id not in source:", n)
    return stores

def check(stores):
    assert isinstance(stores, list) and len(stores) >= 400, "too few stores"
    keys = ["name", "address", "phone", "lat", "lng", "passwords"]   # 捷徑用正規表示式讀，順序不能變
    for s in stores:
        assert [k for k in s if k not in ("google_id", "place_id")] == keys, "format changed: %s" % list(s)
        assert "place_id" not in s or list(s)[list(s).index("lat") - 1] == "place_id" and re.fullmatch("I[0-9A-F]+", s["place_id"]), s["name"]   # 捷徑靠它緊接在 lat 前面來對應門市
        assert re.fullmatch("[A-Za-z0-9_-]{20,}", s.get("google_id", "x" * 20)), s["name"]
        assert '"' not in s["name"] and ";" not in s["name"], s["name"]
        assert all(p.isdigit() for p in s["passwords"]), s["name"]
    assert sum(bool(s["lat"] and s["passwords"]) for s in stores) >= 400, "too few usable stores"

if __name__ == "__main__":
    raw = open(sys.argv[1], "rb").read() if len(sys.argv) > 1 else urllib.request.urlopen(URL, timeout=30).read()
    stores = json.loads(raw); check(stores)
    closed = json.load(open(H + "/data/closed.json"))
    for n in set(closed) - {s["name"] for s in stores}: print("warning: closed store not in source:", n)
    stores = [s for s in stores if s["name"] not in closed]
    stores = merge(stores, json.load(open(H + "/data/overrides.json")), json.load(open(H + "/data/place_ids.json")), json.load(open(H + "/data/coord_fixes.json")), json.load(open(H + "/data/google_ids.json"))); check(stores)
    with open(H + "/data/stores.json", "w") as f: f.write(json.dumps(stores, ensure_ascii=False, indent=1) + "\n")
    print(len(stores), "stores,", sum(bool(s["lat"] and s["passwords"]) for s in stores), "usable")
