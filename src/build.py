"""產生未簽署的捷徑檔 Louisa-WiFi.shortcut（只用捷徑內建動作，不執行 JavaScript）。"""
import itertools, plistlib, uuid, os, json
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VER = json.load(open(H + "/version.json"))
# 發布後由 Actions 更新。不讀 Release 附件：那裡以二進位檔傳回，實機上讀不出內容；raw 是純文字
VER_URL = "https://raw.githubusercontent.com/hoyangtsai/louisa-wifi-shortcut/main/latest.json"
OBJ, NL = "\ufffc", "\n"
URL = "https://raw.githubusercontent.com/hoyangtsai/louisa-wifi-shortcut/%s/data/stores.json" % os.environ.get("DATA_BRANCH", "main")   # 測試版可以改讀分支上的資料
FILE = "LouisaWiFi/stores.txt"
A = []
_n = itertools.count()
def uid(): return str(uuid.uuid5(uuid.NAMESPACE_URL, "louisa-wifi-shortcut/%d" % next(_n))).upper()   # 固定編號，每次產生的檔案都相同

def act(name, out="", **p):
    u = uid()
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
    def __init__(s, name, **p): s.n, s.g, s.p = name, uid(), p
    def __enter__(s):
        A.append({"WFWorkflowActionIdentifier": "is.workflow.actions." + s.n,
                  "WFWorkflowActionParameters": {"GroupingIdentifier": s.g, "WFControlFlowMode": 0, **s.p}}); return s
    def other(s): act(s.n, GroupingIdentifier=s.g, WFControlFlowMode=1)
    def __exit__(s, *a): s.end = act(s.n, "Repeat Results", GroupingIdentifier=s.g, WFControlFlowMode=2)
def If(v, code, **p): return block("conditional", WFCondition=code, WFInput={"Type": "Variable", "Variable": att(v)}, **p)
class menu:   # 從選單中選擇
    def __init__(s, items, *prompt): s.items, s.prompt, s.g = items, prompt, uid()
    def __enter__(s): act("choosefrommenu", GroupingIdentifier=s.g, WFControlFlowMode=0, WFMenuPrompt=tok(*s.prompt), WFMenuItems=s.items); return s
    def case(s, title): act("choosefrommenu", GroupingIdentifier=s.g, WFControlFlowMode=1, WFMenuItemTitle=title)
    def __exit__(s, *a): act("choosefrommenu", GroupingIdentifier=s.g, WFControlFlowMode=2)
def alert(title, *msg): act("alert", WFAlertActionTitle=title, WFAlertActionMessage=tok(*msg), WFAlertActionCancelButtonShown=False)

def fetch(first):
    raw = act("detect.text", "Text", WFInput=att(act("downloadurl", "Contents of URL", WFURL=URL, WFHTTPMethod="GET")))
    with If(raw, 99, WFConditionalActionString='"passwords"') as c:
        new = text("data2 ", WEEK, NL, raw)
        if first:
            with If(local, 101): act("file.createfolder", WFFilePath="LouisaWiFi")
        act("documentpicker.save", "Saved File", WFInput=att(new), WFAskWhereToSave=False, WFFileDestinationPath=FILE, WFSaveFileOverwrite=True)
        if first:
            c.other()
            alert("下載失敗", "拿不到門市資料，請確認網路後再執行一次。")
            act("exit")

note("路易莎 Wi-Fi " + VER["version"] + NL + "找最近的 3 家路易莎，點一家就複製 Wi-Fi 密碼，還能打開地圖看位置。" + NL + "資料存在 iCloud 雲碟的 Shortcuts/LouisaWiFi/stores.txt，刪掉它就會重新下載。")
note("1. 讀本地資料；沒有就下載")
def load():
    return act("detect.text", "Text", WFInput=att(act("documentpicker.open", "File", WFGetFilePath=FILE, WFFileErrorIfNotFound=False, WFShowFilePicker=False)))
local = load()
# 權限對話框：「如果」用到的內容會算進裡面的連線和存檔，iOS 就會多問要不要分享那些內容
# 所以連線和存檔只放在「不包含任何數值」裡，條件是空的就沒有內容可問
with If(match(text("F:", local), "^F:data2 "), 101):   # 沒有檔案，或舊版檔案沒有 data2，就重新下載
    fetch(True)
# 剛下載的內容也要從檔案重讀。「永遠允許」會記住內容來源，第一次用網路的、第二次用檔案的，拷貝密碼就會多問一次
setv("門市檔案", load())

note("2. 整理成一行一家：緯度;經度;店名;密碼")
r = repl(var("門市檔案"), r'[\[\s]*\{\s*"name"\s*:\s*"([^"]*)"[^{}]*?"lat"\s*:\s*([0-9.]+),\s*"lng"\s*:\s*([0-9.]+),\s*"passwords"\s*:\s*\[([^\]]*)\]\s*\},?', NL + "$2;$3;$1;$4@@")
r = repl(r, r'["\s,]*"["\s,]*', " ")
r = repl(r, r"\s*@@\s*", NL)
flat = r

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
with If(n, 0, WFNumberValue="5"):   # 中間多一級，才不用一下子就算 300 多家
    n2 = near(2, 7)
    with If(n2, 0, WFNumberValue="5"):
        n3 = near(1, 2)
        with If(n3, 0, WFNumberValue="3"):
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
        add("門市位置", text(repl(row, r"^[0-9]+;([^;]*);([^;]*);([^;]*);.*$", "$3;$1,$2")))
    setv("距離清單", repl(var("距離清單"), ("(?m)^", low, ";.*$")))

note("7. 顯示清單並複製，再問要不要看地圖")
with If(var("密碼清單"), 100) as c:
    pick = act("choosefromlist", "Chosen Item", WFInput=att(var("密碼清單")), WFChooseFromListActionPrompt="最近的 3 家路易莎，點一家來複製密碼")
    pw = match(pick, "^[0-9]+")
    act("setclipboard", WFInput=att(pw))
    spare = match(var("備用密碼"), "(?m)(?<=^", pw, ";)[0-9 ]+$")
    name = repl(pick, r"^[0-9]+｜| [^ ]+$")
    with menu(["Apple 地圖", "Google 地圖", "不用"], "已複製密碼 ", pw, NL + "連不上再試：", spare, NL + "要在地圖上看「", name, "」的位置嗎？") as m:
        def locate():
            key = repl(name, r"[\\^$.|?*+()\[\]{}]", ".")   # 用店名找，有幾家店密碼相同；括號等符號改成任意字元
            setv("地圖位置", repl(match(var("門市位置"), "(?m)(?<=^", key, ";).*$"), r"\n[\s\S]*$"))
        m.case("Apple 地圖")
        locate()
        m.case("Google 地圖")
        locate()
        setv("用 Google", text("1"))
        m.case("不用")
    c.other()
    alert("沒有找到門市", "請截圖這個畫面。" + NL + "位置：", lat, ", ", lng, NL + "附近門市數：", n, NL + "資料：", match(var("門市檔案"), "data2 [0-9]+"), NL + "距離：", var("距離清單"))

# 沒連網時「取得 URL 內容」會跳錯誤，捷徑又無法攔截錯誤，所以先看有沒有網路位址
offline = match(text("IP:", act("getipaddress", "Current IP Address", WFIPAddressSourceOption="Local", WFIPAddressTypeOption="IPv4")), r"^IP:(?![0-9]+[.][0-9.]+)|^IP:(?=127[.]|169[.]254[.])")
with If(offline, 101):   # 有連網時 offline 是空的，理由同第 1 步。沒連網就安靜略過，下次再更新和檢查
    note("8. 有連網才做：每週一次更新本地資料")
    with If(match(var("門市檔案"), "data2 ", WEEK, r'[\s\S]*?"google_id"'), 101):   # 1.1.6 以前存的檔案沒有 google_id，也要更新
        fetch(False)

with If(var("地圖位置"), 100):   # 要看地圖就到此為止，不在地圖上跳更新提示；下次不看地圖時再檢查新版
    pos = var("地圖位置")
    here = (r'"lat"\s*:\s*', repl(pos, ",.*$"), r'\s*,\s*"lng"\s*:\s*', repl(pos, "^.*,"), r"\s*,")
    data = load()   # 重讀檔案才拿得到剛更新的資料，來源也不變
    encode = lambda *p: act("urlencode", "URL Encoded Text", WFEncodeMode="Encode", WFInput=tok(*p))
    with If(var("用 Google"), 100) as g:
        note("Google 地圖：有編號就直接釘選，沒有就用店名加地址搜尋；沒裝 app 會用瀏覽器打開")
        addr = repl(match(data, r'"address"\s*:\s*"[^"]*"(?=[^{}]*?', *here, ")"), r'^"address"\s*:\s*"|"$')
        gid = repl(match(data, r'"google_id"\s*:\s*"[^"]*"(?=[^{}]*?', *here, ")"), r'^"google_id"\s*:\s*"([^"]*)"$', "&query_place_id=$1")
        act("openurl", WFInput=tok("https://www.google.com/maps/search/?api=1&query=", encode("路易莎咖啡 ", name, ", ", addr), gid))
        g.other()
        note("Apple 地圖：有編號就打開門市的卡片，沒有就在座標上放大頭釘")
        place = match(data, r'I[0-9A-F]+(?="\s*,\s*', *here, ")")
        with If(place, 100) as c:
            act("openurl", WFInput=tok("https://maps.apple.com/place?place-id=", place))
            c.other()
            act("openurl", WFInput=tok("https://maps.apple.com/place?coordinate=", pos, "&name=", encode("路易莎 ", name)))
    act("exit")

with If(offline, 101):
    note("9. 每次都檢查捷徑有沒有新版；build 比這裡大就提示")
    # 用辭典讀，不比對文字，才不受空格和斜線寫法影響
    info = act("detect.dictionary", "Dictionary", WFInput=att(act("detect.text", "Text", WFInput=att(act("downloadurl", "Contents of URL", WFURL=VER_URL, WFHTTPMethod="GET")))))
    value = lambda k: act("getvalueforkey", "Dictionary Value", WFInput=att(info), WFDictionaryKey=k, WFGetDictionaryValueType="Value")
    found = value("build")
    with If(found, 100) as c:
        latest = act("detect.number", "Numbers", WFInput=att(found))
        with If(latest, 2, WFNumberValue=str(VER["build"])):
            act("alert", WFAlertActionTitle="捷徑有新版本", WFAlertActionMessage=tok("目前 " + VER["version"] + "，最新 ", value("version"), NL,
                value("notes"), NL + "按「好」更新，按「取消」略過。"), WFAlertActionCancelButtonShown=True)
            # 不開 Safari：直接下載簽好的檔案，交給「捷徑」打開；同名時系統會問要取代還是保留兩者
            # shortcuts://import-shortcut 只接受 iCloud 連結，不能用
            new = act("setitemname", "Renamed Item", WFInput=att(act("downloadurl", "Contents of URL", WFURL=tok(value("url")), WFHTTPMethod="GET")), WFName="Louisa-WiFi.shortcut")
            act("openin", WFInput=att(new), WFOpenInAskWhenRun=False, WFOpenInAppIdentifier="com.apple.shortcuts",
                WFSelectedApp={"BundleIdentifier": "com.apple.shortcuts", "Name": "Shortcuts", "TeamIdentifier": "0000000000"})
        c.other()
        act("notification", WFNotificationActionTitle="檢查新版失敗", WFNotificationActionBody="讀不到最新版本資訊，不影響剛才複製的密碼。", WFNotificationActionSound=False)

act("exit")   # 明確結束，否則最後一個動作的結果會被當成輸出，從連結啟動時會多問一次

wf = {"WFWorkflowActions": A, "WFWorkflowClientVersion": "2700.0.4", "WFWorkflowMinimumClientVersion": 900,
      "WFWorkflowMinimumClientVersionString": "900", "WFWorkflowIcon": {"WFWorkflowIconStartColor": 4251333119, "WFWorkflowIconGlyphNumber": 59867},  # 橘紅色、Wi-Fi
      "WFWorkflowImportQuestions": [], "WFWorkflowInputContentItemClasses": [], "WFWorkflowOutputContentItemClasses": [],
      "WFWorkflowTypes": [], "WFWorkflowHasOutputFallback": False, "WFWorkflowHasShortcutInputVariables": False}
os.makedirs(H + "/dist", exist_ok=True)
with open(H + "/dist/Louisa-WiFi.shortcut", "wb") as fh: plistlib.dump(wf, fh, fmt=plistlib.FMT_BINARY)
print(len(A), "actions", os.path.getsize(H + "/dist/Louisa-WiFi.shortcut"), "bytes")
