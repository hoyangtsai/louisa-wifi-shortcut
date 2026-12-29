"""小型模擬器：照捷徑檔的動作一步步執行，和直接計算的答案比對。"""
import plistlib, re, os, sys, math, json, random, urllib.parse
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, H + "/src")
VERSION = open(H + "/version.json").read()
NEWER = VERSION.replace('"build": %d' % json.loads(VERSION)["build"], '"build": 999')
ACTS = plistlib.load(open(H + "/dist/Louisa-WiFi.shortcut", "rb"))["WFWorkflowActions"]
RAW = open(H + "/data/stores.json").read()
class Exit(Exception): pass
def num(x): x = float(x); return str(int(x)) if x == int(x) else repr(x)
def run(la, lo, files, week="202652", net=RAW, ver=VERSION, ip="192.168.1.5", choose="不用", pick=0):
    out, V, log, steps = {}, {}, [], [0]
    def val(v):
        if v["Type"] == "ActionOutput": return out.get(v["OutputUUID"], [])
        if v["Type"] == "CurrentDate": return [week]
        return V.get(v["VariableName"], [])
    def s(p):
        if not isinstance(p, dict): return str(p)
        v = p["Value"]
        if p["WFSerializationType"] == "WFTextTokenAttachment": return "\n".join(x if isinstance(x, str) else json.dumps(x) for x in val(v))
        u = v["string"].encode("utf-16-le"); r = ""; i = 0
        for k, a in sorted(v["attachmentsByRange"].items(), key=lambda t: int(t[0][1:].split(",")[0])):
            j = int(k[1:].split(",")[0]); assert u[2*j:2*j+2].decode("utf-16-le") == "\ufffc"
            r += u[2*i:2*j].decode("utf-16-le") + "\n".join(map(str, val(a))); i = j + 1
        return r + u[2*i:].decode("utf-16-le")
    lst = lambda p: val(p["Value"])
    def end(i):
        g = ACTS[i]["WFWorkflowActionParameters"]["GroupingIdentifier"]
        m = [j for j in range(i + 1, len(ACTS)) if ACTS[j]["WFWorkflowActionParameters"].get("GroupingIdentifier") == g]
        return m
    def block(a, b, depth):
        i, last = a, []
        while i < b:
            steps[0] += 1
            n = ACTS[i]["WFWorkflowActionIdentifier"].replace("is.workflow.actions.", ""); p = ACTS[i]["WFWorkflowActionParameters"]
            if n == "comment": i += 1; continue
            if n == "conditional":
                m = end(i); x = val(p["WFInput"]["Variable"]["Value"]); t = "\n".join(map(str, x)); c = p["WFCondition"]
                ok = {99: lambda: p["WFConditionalActionString"] in t, 100: lambda: bool(t), 101: lambda: not t, 2: lambda: float(t or 0) > float(p["WFNumberValue"]), 0: lambda: float(t or 0) < float(p["WFNumberValue"])}[c]()
                if ok: last = block(i + 1, m[0], depth)
                elif len(m) == 2: last = block(m[0] + 1, m[1], depth)
                i = m[-1] + 1; continue
            if n in ("repeat.each", "repeat.count"):
                e = end(i)[-1]; items = lst(p["WFInput"]) if n == "repeat.each" else range(p["WFRepeatCount"]); res = []
                name = "Repeat Item" + (" %d" % (depth + 1) if depth else "")
                for it in list(items):
                    if n == "repeat.each": V[name] = [it]
                    res += block(i + 1, e, depth + 1)
                out[ACTS[e]["WFWorkflowActionParameters"]["UUID"]] = res; last = res; i = e + 1; continue
            if n == "choosefrommenu":
                m = end(i); assert [ACTS[j]["WFWorkflowActionParameters"].get("WFMenuItemTitle") for j in m[:-1]] == p["WFMenuItems"]
                log.append(("menu", s(p["WFMenuPrompt"]))); k = p["WFMenuItems"].index(choose)
                last = block(m[k] + 1, m[k + 1], depth); i = m[-1] + 1; continue
            r = None
            if n == "documentpicker.open": r = [files[p["WFGetFilePath"]]] if p["WFGetFilePath"] in files else []
            elif n in ("detect.text", "gettext"): t = s(p.get("WFInput") or p["WFTextActionText"]); r = [t] if t else []
            elif n == "downloadurl":
                if net is None: raise ConnectionError(log)
                u = s(p["WFURL"]); v = "latest.json" in u; r = ["<file>" if u.endswith(".shortcut") else ver if v else net]; log.append(("get", u) if u.endswith(".shortcut") else "version" if v else "download")
            elif n == "getipaddress": r = [ip] if ip else []
            elif n == "file.createfolder": r = []; log.append("mkdir")
            elif n == "documentpicker.save": files[p["WFFileDestinationPath"]] = s(p["WFInput"]); r = []; log.append("save")
            elif n == "setvariable": V[p["WFVariableName"]] = list(lst(p["WFInput"])); r = []
            elif n == "appendvariable": V.setdefault(p["WFVariableName"], []); V[p["WFVariableName"]] = V[p["WFVariableName"]] + list(lst(p["WFInput"])); r = []
            elif n == "getcurrentlocation": r = ["loc"]
            elif n == "properties.locations": r = [la if p["WFContentItemPropertyName"] == "Latitude" else lo]
            elif n == "text.match": r = [m.group(0) for m in re.finditer(s(p["WFMatchTextPattern"]), s(p["text"]))]
            elif n == "text.replace":
                rep = s(p.get("WFReplaceTextReplace", ""))
                r = [re.sub(s(p["WFReplaceTextFind"]), lambda m: re.sub(r"\$(\d)", lambda k: m.group(int(k[1])) or "", rep), s(p["WFInput"]))]
            elif n == "calculateexpression":
                e = s(p["Input"]); assert re.fullmatch(r"[0-9.+\-*/()sqrt]+", e), e; r = [num(eval(e, {"sqrt": math.sqrt}))]
            elif n == "round": r = [num(round(float(s(p["WFInput"]))))]
            elif n == "count": r = [str(len(lst(p["Input"])))]
            elif n == "text.combine": r = ["\n".join(lst(p["text"]))]
            elif n == "statistics": x = [float(v) for v in lst(p["Input"])]; r = [num(min(x))] if x else []
            elif n == "choosefromlist": log.append(("list", lst(p["WFInput"]))); r = [lst(p["WFInput"])[min(pick, len(lst(p["WFInput"])) - 1)]]
            elif n == "setclipboard": log.append(("copy", s(p["WFInput"]))); r = []
            elif n == "notification": log.append(("notify", s(p["WFNotificationActionBody"]))); r = []
            elif n == "alert": log.append(("alert", s(p["WFAlertActionMessage"]))); r = []
            elif n == "detect.dictionary":
                try: r = [json.loads(s(p["WFInput"]))]
                except ValueError: r = []
            elif n == "getvalueforkey": r = [str(d[p["WFDictionaryKey"]]) for d in lst(p["WFInput"]) if p["WFDictionaryKey"] in d]
            elif n == "detect.number": r = lst(p["WFInput"])
            elif n == "setitemname": r = [p["WFName"]] if lst(p["WFInput"]) else []
            elif n == "openin": log.append(("open", p["WFOpenInAppIdentifier"], s(p["WFInput"]))); r = []
            elif n == "openurl": log.append(("open", s(p["WFInput"]))); r = []
            elif n == "urlencode": assert p["WFEncodeMode"] == "Encode"; r = [urllib.parse.quote(s(p["WFInput"]), safe="")]
            elif n == "exit":
                if i == len(ACTS) - 1: return last   # 正常結束
                raise Exit(log)
            else: raise SystemExit("unknown " + n)
            out[p["UUID"]] = r; last = r; i += 1
        return last
    block(0, len(ACTS), 0)
    return log, steps[0]
# 連線和存檔外層的條件只能是「不包含任何數值」或下載回來的內容，否則 iOS 會多問權限（見 build.py 第 1 步）
def guards():
    stack = []
    for a in ACTS:
        n, p = a["WFWorkflowActionIdentifier"].rsplit("is.workflow.actions.", 1)[-1], a["WFWorkflowActionParameters"]
        if n == "conditional":
            if p["WFControlFlowMode"] == 0: stack.append((p["WFCondition"], p.get("WFConditionalActionString")))
            elif p["WFControlFlowMode"] == 1: stack[-1] = ("else",) + stack[-1]
            else: stack.pop()
        elif n == "documentpicker.save" or n == "downloadurl" and isinstance(p["WFURL"], str): yield n, list(stack)
G = list(guards()); assert len(G) == 5 and all(c in ((101, None), (99, '"passwords"')) for _, g in G for c in g), G
# 門市資料只能有一個來源（檔案），否則按過「永遠允許」，拷貝密碼還是會再問一次
assert sum(a["WFWorkflowActionParameters"].get("WFVariableName") == "門市檔案" for a in ACTS) == 1
S = json.loads(RAW)
S = [x for x in S if x["lat"] > 20 and x["passwords"]]; print(len(S), "stores")
dist = lambda x, a, b: math.hypot((x["lat"] - a) * 110800, (x["lng"] - b) * 101300)
files = {}
log, _ = run("25.033", "121.5654", files); print("first:", [l if isinstance(l, str) else l[0] for l in log]); print("\n".join(log[3][1])); print(log[4:])
print("second:", [l if isinstance(l, str) else l[0] for l in run("25.033", "121.5654", files)[0]])
print("next week:", [l if isinstance(l, str) else l[0] for l in run("25.033", "121.5654", files, "202653")[0]])
for ip in ("", "127.0.0.1", "169.254.3.4"):   # 沒連網：照樣複製，不連線也不跳錯誤
    off = run("25.033", "121.5654", files, "202702", None, ip=ip)[0]; assert [l[0] for l in off] == ["list", "copy", "menu"], off
print("offline: no error")
try: run("25.033", "121.5654", {}, net="404: Not Found")
except Exit as e: print("bad download:", e.args[0])
random.seed(1); bad = 0; mx = 0; N = 400
for k in range(N):
    x = random.choice(S); sp = random.choice([0.0005, 0.01, 0.05, 0.3])
    a, b = x["lat"] + random.uniform(-sp, sp), x["lng"] + random.uniform(-sp, sp)
    log, st = run(repr(a), repr(b), dict(files)); mx = max(mx, st)
    got = {r.split("｜")[1].rsplit(" ", 1)[0] for r in next(l for l in log if l[0] == "list")[1]}
    want = [y["name"] for y in sorted(S, key=lambda y: dist(y, a, b))[:3]]
    miss = [w for w in want if w not in got]
    if miss: bad += 1; print("diff", round(a, 4), round(b, 4), [(w, round(dist(next(y for y in S if y["name"] == w), a, b))) for w in want], got) if bad < 6 else None
print("mismatch", bad, "of", N, "max steps", mx)
print([x["name"] for x in S if len(str(x["lat"]).split(".")[1]) < 2 or len(str(x["lng"]).split(".")[1]) < 2])

for a, b in (("24.99692", "121.31834"), ("25.0418", "121.5436"), ("22.7583", "121.1444"), ("24.9576", "121.2255")):
    log, st = run(a, b, dict(files)); print(a, b, st, "steps"); print("\n".join(log[0][1]))
from collections import Counter
print("same spot:", [k for k, v in Counter((x["lat"], x["lng"]) for x in S).items() if v > 1])

old = {"LouisaWiFi/stores.txt": "updated 202652\n" + RAW}
up = [l if isinstance(l, str) else l[0] for l in run("25.033", "121.5654", old)[0]]; print("upgrade from 1.0:", up)
assert up[:3] == ["download", "save", "list"] and old["LouisaWiFi/stores.txt"].startswith("data2 ")
chk = [run(repr(x["lat"]), repr(x["lng"]), dict(files))[0] for x in S[::6]]
assert all(r[0] == "0" for l in chk for r in l[0][1]) and all(l[1][1][0] == "0" for l in chk); print("leading 0 in", len(chk), "runs; sample", chk[0][2])

same = run("25.033", "121.5654", dict(files), "202701")[0]; new = run("25.033", "121.5654", dict(files), "202701", ver=NEWER)[0]; gone = run("25.033", "121.5654", dict(files), "202701", ver="404: Not Found")[0]
assert not any(l[0] in ("alert", "open") for l in same + gone) and new[-1][0] == "open"; now = run("25.033", "121.5654", dict(files), "202653", ver=NEWER)[0]; assert "download" not in now and now[-1][0] == "open"   # 同一週也要提示
assert gone[-1][0] == "notify" and "讀不到" in gone[-1][1]; print("update prompt:", new[-3:])
compact = json.dumps(json.loads(NEWER), ensure_ascii=False, separators=(",", ":")).replace("/", "\\/")   # 捷徑可能重新排版 JSON
assert run("25.033", "121.5654", dict(files), "202701", ver=compact)[0][-3:] == new[-3:]; print("reformatted version.json OK")

# 打開地圖：連結要指向剛才點的那家，開完就結束
def go(a, b, k, fs=files, app="Apple 地圖", **kw):
    try: run(repr(a), repr(b), dict(fs), pick=k, choose=app, **kw)
    except Exit as e: return e.args[0]
    raise AssertionError("did not stop after opening the map")
kinds = set()
def check_google(a, b, k):
    log = go(a, b, k, app="Google 地圖", week="202653"); assert [l[0] for l in log] == ["list", "copy", "menu", "open"], log
    row = log[0][1][min(k, len(log[0][1]) - 1)]; u = urllib.parse.urlsplit(log[-1][1]); q = urllib.parse.parse_qs(u.query)
    name = row.split("｜")[1].rsplit(" ", 1)[0]; y = next(y for y in S if y["name"] == name)
    assert u.netloc + u.path == "www.google.com/maps/search/" and q == {"api": ["1"], "query": ["路易莎咖啡 %s, %s" % (name, y["address"])], **({"query_place_id": [y["google_id"]]} if "google_id" in y else {})} and " " not in log[-1][1], (row, q)
    return log
def check_map(a, b, k):
    log = go(a, b, k, week="202653"); assert [l[0] for l in log] == ["list", "copy", "menu", "open"], log
    row = log[0][1][min(k, len(log[0][1]) - 1)]; u = urllib.parse.urlsplit(log[-1][1]); q = urllib.parse.parse_qs(u.query)
    assert u.netloc + u.path == "maps.apple.com/place" and " " not in log[-1][1]
    name = row.split("｜")[1].rsplit(" ", 1)[0]; assert "「" + name + "」" in log[2][1], log[2]
    y = next(y for y in S if y["name"] == name)
    if "place_id" in y: assert q == {"place-id": [y["place_id"]]}, (row, q)
    else: assert q["name"] == ["路易莎 " + name] and [y["lat"], y["lng"]] == [float(v) for v in q["coordinate"][0].split(",")], (row, q)
    kinds.add("place_id" in y)
    return log
for i in range(300):
    x = random.choice(S); sp = random.choice([0, 0.0005, 0.01, 0.05, 0.3]); g = check_map(x["lat"] + random.uniform(-sp, sp), x["lng"] + random.uniform(-sp, sp), i % 3); check_google(x["lat"] + random.uniform(-sp, sp), x["lng"] + random.uniform(-sp, sp), i % 3)
for a, b in ((25.0465, 121.5440), (24.33, 120.70)):   # 相鄰且密碼相同的門市
    for k in range(3): check_map(a, b, k); print("google ok:", check_google(a, b, k)[-1])
for x in S:   # 每一家都點一次；相同位置附近的店也不能開錯
    k = [r.split("｜")[1].rsplit(" ", 1)[0] for r in run(repr(x["lat"]), repr(x["lng"]), dict(files))[0][0][1]].index(x["name"])
    check_map(x["lat"], x["lng"], k); check_google(x["lat"], x["lng"], k)
check_map(25.026, 121.4194, 0); assert kinds == {True, False}; print("map ok:", g[-2:])
assert [l if isinstance(l, str) else l[0] for l in go(25.033, 121.5654, 0, week="202701", ver=NEWER)][-3:] == ["download", "save", "open"]   # 仍會每週更新資料，但不跳新版提示
bare = {"LouisaWiFi/stores.txt": re.sub(r'\n  "(?:place|google)_id": "[^"]*",', "", files["LouisaWiFi/stores.txt"])}   # 1.1.4 存的檔案，同一週也要更新，當次就能用
up = go(25.026, 121.4194, 0, fs=bare, week="202653"); assert [l if isinstance(l, str) else l[0] for l in up][-3:] == ["download", "save", "open"] and "place-id=" in up[-1][1], up
assert "coordinate=" in go(25.026, 121.4194, 0, fs=bare, week="202653", net=None, ip="")[-1][1]
assert go(25.033, 121.5654, 0, week="202702", net=None, ip="")[-1][0] == "open"   # 沒連網也能開
V = json.loads(VERSION); assert "/v%s/" % V["version"] in V["url"], "version.json 的 url 要換成新標籤"
assert bad <= N * 0.02, "too many wrong results"; print("ALL OK")
