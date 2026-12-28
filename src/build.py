"""產生未簽署的捷徑檔 Louisa-WiFi.shortcut（只用捷徑內建動作，不執行 JavaScript）。"""
import plistlib, uuid, os, json
from patch import P, EXTRA_PW
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VER = json.load(open(H + "/version.json"))
VER_URL = "https://raw.githubusercontent.com/hoyangtsai/louisa-wifi-shortcut/main/version.json"
OBJ, NL = "\ufffc", "\n"
URL = "https://raw.githubusercontent.com/madeyexz/louisa-wifi/main/data/stores.json"
FILE = "LouisaWiFi/stores.txt"
A = []
SRC = {s["name"]: s for s in json.load(open(H + "/data/stores.json"))}
FIX = NL.join("+%s;%s;%s; %s" % (la, lo, n, " ".join(SRC[n]["passwords"])) for n, (la, lo, _) in P.items())
FIX += NL + NL.join("+%s;%s;%s; %s" % (SRC[n]["lat"], SRC[n]["lng"], n, " ".join(p)) for n, p in EXTRA_PW.items())

def act(name, out="", **p):
    u = str(uuid.uuid4()).upper()
    A.append({"WFWorkflowActionIdentifier": "is.workflow.actions." + name, "WFWorkflowActionParameters": {"UUID": u, **p}})
    return {"OutputUUID": u, "OutputName": out or name, "Type": "ActionOutput"}
var = lambda n: {"Type": "Variable", "VariableName": n}
WEEK = {"Type": "CurrentDate", "Aggrandizements": [{"Type": "WFDateFormatVariableAggrandizement", "WFDateFormatStyle": "Custom",
        "WFDateFormat": "YYYYww", "WFISO8601IncludeTime": False}]}
att = lambda v: {"Value": v, "WFSerializationType": "WFTextTokenAttachment"}
def tok(*parts):   # 字串與變數混排；位置以 UTF-16 單位計
    s, ats = "", {}
    for x in parts:
        if isinstance(x, dict): ats["{%d, 1}" % (len(s.encode("utf-16-le")) // 2)] = x; s += OBJ
        else: s += x
    return {"Value": {"string": s, "attachmentsByRange": ats}, "WFSerializationType": "WFTextTokenString"}

text = lambda *p: act("gettext", "Text", WFTextActionText=tok(*p))
setv = lambda n, v: act("setvariable", WFVariableName=n, WFInput=att(v))
add = lambda n, v: act("appendvariable", WFVariableName=n, WFInput=att(v))
note = lambda s: A.append({"WFWorkflowActionIdentifier": "is.workflow.actions.comment", "WFWorkflowActionParameters": {"WFCommentActionText": s}})
def match(v, *pat): return act("text.match", "Matches", text=tok(v), WFMatchTextPattern=tok(*pat), WFMatchTextCaseSensitive=False)
def repl(v, find, *to):
    p = dict(WFInput=tok(v), WFReplaceTextFind=tok(*find) if isinstance(find, tuple) else find, WFReplaceTextRegularExpression=True)
    if to: p["WFReplaceTextReplace"] = tok(*to)
    return act("text.replace", "Updated Text", **p)
calc = lambda *p: act("calculateexpression", "Calculation Result", Input=tok(*p))

class block:   # 如果 / 重複
    def __init__(s, name, **p): s.n, s.g, s.p = name, str(uuid.uuid4()).upper(), p
    def __enter__(s):
        A.append({"WFWorkflowActionIdentifier": "is.workflow.actions." + s.n,
                  "WFWorkflowActionParameters": {"GroupingIdentifier": s.g, "WFControlFlowMode": 0, **s.p}}); return s
    def other(s): act(s.n, GroupingIdentifier=s.g, WFControlFlowMode=1)
    def __exit__(s, *a): s.end = act(s.n, "Repeat Results", GroupingIdentifier=s.g, WFControlFlowMode=2)
def If(v, code, **p): return block("conditional", WFCondition=code, WFInput={"Type": "Variable", "Variable": att(v)}, **p)
def alert(title, *msg): act("alert", WFAlertActionTitle=title, WFAlertActionMessage=tok(*msg), WFAlertActionCancelButtonShown=False)

def fetch(first):
    raw = act("detect.text", "Text", WFInput=att(act("downloadurl", "Contents of URL", WFURL=URL, WFHTTPMethod="GET")))
    with If(raw, 99, WFConditionalActionString='"passwords"') as c:
        new = text("updated ", WEEK, NL, raw)
        if first: act("file.createfolder", WFFilePath="LouisaWiFi")
        act("documentpicker.save", "Saved File", WFInput=att(new), WFAskWhereToSave=False, WFFileDestinationPath=FILE, WFSaveFileOverwrite=True)
        if first:
            setv("門市檔案", new)
            c.other()
            alert("下載失敗", "拿不到門市資料，請確認網路後再執行一次。")
            act("exit")

note("路易莎 Wi-Fi " + VER["version"] + NL + "找最近的 3 家路易莎，點一家就複製 Wi-Fi 密碼。" + NL + "資料存在 iCloud 雲碟的 Shortcuts/LouisaWiFi/stores.txt，刪掉它就會重新下載。")
note("1. 讀本地資料；沒有就下載")
f = act("documentpicker.open", "File", WFGetFilePath=FILE, WFFileErrorIfNotFound=False, WFShowFilePicker=False)
local = act("detect.text", "Text", WFInput=att(f))
setv("門市檔案", local)
with If(local, 99, WFConditionalActionString='"passwords"') as c:
    c.other()
    fetch(True)

note("2. 整理成一行一家：緯度;經度;店名;密碼")
r = repl(var("門市檔案"), r'[\[\s]*\{\s*"name"\s*:\s*"([^"]*)"[^{}]*?"lat"\s*:\s*([0-9.]+),\s*"lng"\s*:\s*([0-9.]+),\s*"passwords"\s*:\s*\[([^\]]*)\]\s*\},?', NL + "$2;$3;$1;$4@@")
r = repl(r, r'["\s,]*"["\s,]*', " ")
r = repl(r, r"\s*@@\s*", NL)
note("來源缺座標或密碼的門市，用這份補上；來源之後有完整資料時，以來源為準")
r = text(text(FIX), NL, r)
r = repl(r, r"(?m)^[+][0-9.]+;[0-9.]+;([^;\n]*);[^\n]*\n(?=(?s:.*)\n2[0-9][.][0-9]*;[0-9.]*;\1; *[0-9])", "")
r = repl(r, r"(?m)^[+]", "")
note("密碼一律先用含區碼 0 的完整電話，例如 03、02、07 開頭")
flat = repl(r, r"; *([1-9][0-9]*) (0[0-9]+)", "; $2 $1")

note("3. 目前位置")
loc = act("getcurrentlocation", "Current Location")
lat = text(act("properties.locations", "Latitude", WFInput=att(loc), WFContentItemPropertyName="Latitude"))
lng = text(act("properties.locations", "Longitude", WFInput=att(loc), WFContentItemPropertyName="Longitude"))

note("4. 先只看附近一小格，不夠 3 家再放大範圍")
TAIL = "[0-9]*;[^;" + NL + "]*; *[0-9][0-9 ]*"
def near(digits, reach):
    def side(v):
        n = repl(v, r"^([0-9]+)[.,]([0-9]{%d}).*$" % digits, "$1$2")
        parts = []
        for k in range(-reach, reach + 1):
            parts += [calc(n, "+%d" % k if k >= 0 else str(k)), "|"]
        t = repl(text(*parts[:-1]), r"[,\s]")
        return repl(t, r"([0-9]+)([0-9]{%d})" % digits, "$1[.]$2")
    a, b = side(lat), side(lng)
    m = match(flat, "(?m)^(?:", a, ")[0-9]*;(?:", b, ")" + TAIL)
    setv("候選門市", m)
    return act("count", "Count", WFCountType="Items", Input=att(m))
n = near(2, 2)
with If(n, 0, WFNumberValue="5"):
    n2 = near(1, 2)
    with If(n2, 0, WFNumberValue="3"):
        setv("候選門市", match(flat, "(?m)^2[0-9][.][0-9]*;[0-9.]*" + TAIL[6:]))

note("5. 算距離（公分，加 100 避免位數不足）")
with block("repeat.each", WFInput=att(var("候選門市"))) as loop:
    line = text(var("Repeat Item"))
    e = repl(line, r"^([0-9.]+);([0-9.]+);.*$", "sqrt(($1-", lat, ")*110800*($1-", lat, ")*110800+($2-", lng, ")*101300*($2-", lng, ")*101300)*100+100")
    d = act("round", "Rounded Number", WFInput=att(calc(e)), WFRoundMode="Normal", WFRoundTo="Ones Place")
    ds = repl(text(d), r"[,\s]")
    text(ds, ";", line)
setv("距離清單", act("text.combine", "Combined Text", text=att(loop.end), WFTextSeparator="New Lines"))

note("6. 取最近的 3 家，每家一列，只放第一組密碼")
for _ in range(3):
    nums = match(var("距離清單"), r"(?m)^[0-9]+(?=;)")
    low = repl(text(act("statistics", "Statistics", Input=att(nums), WFStatisticsOperation="Minimum")), r"[,\s]|[.]0*$")
    row = text(match(var("距離清單"), "(?m)^", low, ";.*$"))
    tenth = act("round", "Rounded Number", WFInput=att(calc(low, "/10000")), WFRoundMode="Normal", WFRoundTo="Ones Place")   # 0.1 公里
    far = repl(text(low, ";", tenth), r"^([0-9]{1,3})[0-9]{2};.*$", "$1公尺")
    far = repl(far, r"^[0-9]{6,};([0-9]+)([0-9])$", "$1.$2公里")
    shop = repl(row, r"^[0-9]+;[^;]*;[^;]*;([^;]*); *([0-9]+).*$", "$2｜$1 ", far)
    with If(row, 100):
        add("密碼清單", shop)
        add("備用密碼", text(repl(row, r"^[0-9]+;[^;]*;[^;]*;[^;]*; *([0-9]+) *(.*)$", "$1;$2")))
    setv("距離清單", repl(var("距離清單"), ("(?m)^", low, ";.*$")))

note("7. 顯示清單並複製")
with If(var("密碼清單"), 100) as c:
    pick = act("choosefromlist", "Chosen Item", WFInput=att(var("密碼清單")), WFChooseFromListActionPrompt="最近的 3 家路易莎，點一家來複製密碼")
    pw = match(pick, "^[0-9]+")
    act("setclipboard", WFInput=att(pw))
    spare = match(var("備用密碼"), "(?m)(?<=^", pw, ";)[0-9 ]+$")
    act("notification", WFNotificationActionTitle="已複製 Wi-Fi 密碼", WFNotificationActionBody=tok(pick, NL + "連不上再試：", spare), WFNotificationActionSound=False)
    c.other()
    alert("沒有找到門市", "請截圖這個畫面。" + NL + "位置：", lat, ", ", lng, NL + "附近門市數：", n, NL + "資料：", match(var("門市檔案"), "updated [0-9]+"), NL + "距離：", var("距離清單"))

note("8. 每週一次，在最後更新本地資料")
with If(match(var("門市檔案"), "updated ", WEEK), 101):
    fetch(False)
    note("9. 同時檢查捷徑有沒有新版；build 比這裡大就提示")
    info = act("detect.text", "Text", WFInput=att(act("downloadurl", "Contents of URL", WFURL=VER_URL, WFHTTPMethod="GET")))
    found = match(info, r'(?<="build": )[0-9]+')
    with If(found, 100):
        latest = act("detect.number", "Numbers", WFInput=att(found))
        with If(latest, 2, WFNumberValue=str(VER["build"])):
            act("alert", WFAlertActionTitle="捷徑有新版本", WFAlertActionMessage=tok("目前 " + VER["version"] + "，最新 ", match(info, r'(?<="version": ")[^"]+'), NL,
                match(info, r'(?<="notes": ")[^"]+'), NL + "按「好」開啟下載頁，按「取消」略過。"), WFAlertActionCancelButtonShown=True)
            act("openurl", WFInput=tok(match(info, r'(?<="url": ")[^"]+')))

wf = {"WFWorkflowActions": A, "WFWorkflowClientVersion": "2700.0.4", "WFWorkflowMinimumClientVersion": 900,
      "WFWorkflowMinimumClientVersionString": "900", "WFWorkflowIcon": {"WFWorkflowIconStartColor": 2071128575, "WFWorkflowIconGlyphNumber": 59511},
      "WFWorkflowImportQuestions": [], "WFWorkflowInputContentItemClasses": [], "WFWorkflowOutputContentItemClasses": [],
      "WFWorkflowTypes": [], "WFWorkflowHasOutputFallback": False, "WFWorkflowHasShortcutInputVariables": False}
with open(H + "/dist/Louisa-WiFi.shortcut", "wb") as fh: plistlib.dump(wf, fh, fmt=plistlib.FMT_BINARY)
print(len(A), "actions", os.path.getsize(H + "/dist/Louisa-WiFi.shortcut"), "bytes")
