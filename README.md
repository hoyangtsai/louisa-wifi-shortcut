# 路易莎 Wi-Fi 捷徑

在 iPhone、iPad 或 Mac 上執行，會依目前位置列出最近的 3 家路易莎，點一家就複製 Wi-Fi 密碼。網路名稱是 `LouisaCoffee`。

## 安裝

在 iPhone、iPad 或 Mac 上下載 [最新版捷徑](https://github.com/hoyangtsai/louisa-wifi-shortcut/releases/latest/download/Louisa-WiFi.shortcut)，打開後按「加入捷徑」。

第一次執行時，請允許取用位置、連線到 GitHub 和存取檔案。更新時會多一份捷徑，加入新版後請刪掉舊的。

## 運作方式

1. 第一次執行時下載門市資料，存到 iCloud 雲碟的 `Shortcuts/LouisaWiFi/stores.txt`，之後都讀這份檔案。
2. 用目前位置算出最近的 3 家。一公里以下顯示公尺，以上顯示公里。
3. 複製帶區碼 0 的完整號碼，其他候選寫法列在通知裡。
4. 每週第一次使用時，在最後更新門市資料，並讀取最新 Release 的 `version.json`，檢查捷徑有沒有新版。

## 密碼準確度

密碼是用門市電話推算的，不保證正確，請以店內張貼的為準。

## 修正門市資料

修改 `data/overrides.json` 並推送到 `main`，GitHub Actions 會重新產生 `data/stores.json`。使用者最晚在下一週使用時會拿到，不必重裝。

- `lat`、`lng`：只在來源缺座標時使用
- `passwords`：一律取代來源的密碼，第一組是會被複製的那組

每週一會自動抓來源的最新資料再合併一次。不要直接修改 `data/stores.json`，會被覆蓋。

## 發布新版

1. 修改 `src/build.py`，更新 `CHANGELOG.md`，以及 `version.json` 的 `version`、`notes`，`build` 加 1。
2. 推送到 `main`，再打上同版本的標籤：

```sh
git tag v1.2.0
git push origin v1.2.0
```

GitHub Actions 會產生捷徑、跑測試、簽署、核對簽好的檔案，再發布到 Releases。

Apple 的 `shortcuts sign` 需要登入 iCloud 的 Mac，GitHub 的主機做不到，所以簽署用的是第三方服務 [ShortcutySign](https://sign.shortcuty.app/)，檔案會上傳到它的伺服器。發布前會拆開簽好的檔案，確認動作和這裡產生的完全相同，不同就停止發布。

`tests/simulate.py` 只模擬動作的邏輯，不能取代實機測試。

## 資料來源

門市資料與電話推算規則來自 [madeyexz/louisa-wifi](https://github.com/madeyexz/louisa-wifi)，採 MIT 授權，授權條款在 `data/LICENSE-louisa-wifi`。補充的座標參考 Google 地圖。這個專案與路易莎咖啡無關。
