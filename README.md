# 路易莎 Wi-Fi 捷徑

在 iPhone、iPad 或 Mac 上執行，會依目前位置列出最近的 3 家路易莎，點一家就複製 Wi-Fi 密碼。網路名稱是 `LouisaCoffee`。

## 安裝

`dist/Louisa-WiFi.shortcut` 還沒簽署，要先簽署才能匯入。

在 Mac 上：

```sh
shortcuts sign --mode anyone --input dist/Louisa-WiFi.shortcut --output "路易莎 Wi-Fi.shortcut"
open "路易莎 Wi-Fi.shortcut"
```

第一次執行時，請允許取用位置、連線到 GitHub 和存取檔案。

## 運作方式

1. 第一次執行時下載門市資料，存到 iCloud 雲碟的 `Shortcuts/LouisaWiFi/stores.txt`，之後都讀這份檔案。
2. 用目前位置算出最近的 3 家。一公里以下顯示公尺，以上顯示公里。
3. 複製帶區碼 0 的完整號碼，其他候選寫法列在通知裡。
4. 每週第一次使用時，在最後更新門市資料，並讀取 `version.json` 檢查捷徑有沒有新版。

## 密碼準確度

密碼是用門市電話推算的，不保證正確，請以店內張貼的為準。來源缺少的 40 家座標和 1 家密碼補在 `src/patch.py`。

## 發布新版

1. 修改 `src/build.py`，並更新 `version.json` 的 `version`、`notes`，`build` 加 1。
2. 執行 `python3 src/build.py` 和 `python3 tests/simulate.py`，最後要看到 `ALL OK`。
3. 在 Mac 上簽署並匯入，再從「捷徑」App 拷貝 iCloud 連結。
4. 把連結填進 `version.json` 的 `url`，再推送到 `main`。舊版最晚在下一週使用時會提示更新。

`tests/simulate.py` 只模擬動作的邏輯，不能取代實機測試。

## 資料來源

門市資料與電話推算規則來自 [madeyexz/louisa-wifi](https://github.com/madeyexz/louisa-wifi)，採 MIT 授權，授權條款在 `data/LICENSE-louisa-wifi`。補充的座標參考 Google 地圖。這個專案與路易莎咖啡無關。
