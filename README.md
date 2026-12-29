# 路易莎 Wi-Fi 捷徑

在 iPhone、iPad 或 Mac 上執行，會依目前位置列出最近的 3 家路易莎，點一家就複製 Wi-Fi 密碼，還可以打開 Apple 地圖或 Google 地圖看門市位置。網路名稱是 `LouisaCoffee`。

## 安裝

在 iPhone、iPad 或 Mac 上下載 [最新版捷徑](https://github.com/hoyangtsai/louisa-wifi-shortcut/releases/latest/download/Louisa-WiFi.shortcut)，打開後按「加入捷徑」。

第一次執行時，請允許取用位置、連線到 GitHub 和存取檔案。有新版時會跳出提示，按「好」就會下載並打開新版，選「取代」即可換掉舊的。

## 運作方式

1. 第一次執行時下載門市資料，存到 iCloud 雲碟的 `Shortcuts/LouisaWiFi/stores.txt`，之後都讀這份檔案。
2. 用目前位置算出最近的 3 家。一公里以下顯示公尺，以上顯示公里。
3. 複製帶區碼 0 的完整號碼，其他候選寫法列在選單裡。接著可以選 Apple 地圖或 Google 地圖，顯示剛才點的門市（Apple 地圖需要 iOS 18.4 或 macOS 15.4 以上；Google 地圖有編號就直接釘選，沒有就用店名加地址搜尋，沒裝 app 會用瀏覽器打開）。
4. 每週第一次使用時，在最後更新門市資料。
5. 每次執行都在最後讀取 `latest.json`，檢查捷徑有沒有新版。沒連網時第 4、5 步會略過，選擇打開地圖時也不檢查新版。發布後由 GitHub Actions 更新這個檔案，不要手動修改。

## 密碼準確度

密碼是用門市電話推算的，不保證正確，請以店內張貼的為準。

## 修正門市資料

修改 `data/overrides.json` 並推送到 `main`，GitHub Actions 會重新產生 `data/stores.json`。使用者最晚在下一週使用時會拿到，不必重裝。

- `lat`、`lng`：只在來源缺座標時使用
- `passwords`：一律取代來源的密碼，第一組是會被複製的那組

`data/place_ids.json` 是門市名稱對應的 Apple 地圖編號，用來直接打開門市的卡片。沒有編號的門市會改用座標放大頭釘。門市搬遷時要更新或刪掉編號。`data/google_ids.json` 是同樣用途的 Google 地圖編號（place ID），沒有編號的門市改用店名加地址搜尋。

`data/coord_fixes.json` 修正來源中標錯位置的門市，多數是偏西約 220 公尺，格式是 `[[來源緯度, 經度], [修正後緯度, 經度]]`。來源的座標一改，這筆修正就不再套用。

`data/closed.json` 列出已經歇業、但來源還沒拿掉的門市，這些門市不會出現在清單裡。重新開業時刪掉那一行。

每週一會自動抓來源的最新資料再合併一次。不要直接修改 `data/stores.json`，會被覆蓋。

## 發布新版

1. 修改 `src/build.py`，更新 `CHANGELOG.md`，以及 `version.json` 的 `version`、`notes` 和 `url` 裡的標籤，`build` 加 1。
2. 提交後，在登入 iCloud 的 Mac 上執行：

```sh
./release.sh
```

腳本會產生捷徑、跑測試、用 Apple 的 `shortcuts sign` 簽署，再打標籤並推送。GitHub Actions 會重新產生一次，確認簽好的檔案和原始碼一致，再發布到 Releases。

簽署不能在 GitHub Actions 上做，因為 `shortcuts sign` 需要登入 iCloud。

`tests/simulate.py` 只模擬動作的邏輯，不能取代實機測試。

## 資料來源

門市資料與電話推算規則來自 [madeyexz/louisa-wifi](https://github.com/madeyexz/louisa-wifi)，採 MIT 授權，授權條款在 `data/LICENSE-louisa-wifi`。補充和修正的座標參考 Google 地圖和 Apple 地圖。這個專案與路易莎咖啡無關。
