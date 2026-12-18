# PokéPit ♡

免費、無廣告的個人粉絲情報站。台灣時間、活動分類、收藏、行事曆匯出、F1 賽程／積分、新聞標題與原文連結。

## 預覽
直接在電腦瀏覽器開啟 index.html。內建 2027 官方賽程日期快照；寶可夢與 F1 API 若瀏覽器跨來源請求允許，會自動同步。未取得的資料不顯示假內容。新聞需要下列部署。手機的檔案預覽可能不執行 JavaScript。

## 正式部署
1. 建立免費 GitHub 公開 repository，分支 main。把本資料夾內所有檔案（含隱藏的 .github）放入 repository 根目錄並提交。
   若使用 iPhone，先上傳 index.html、manifest.webmanifest、sw.js、icon.png、welcome.png、update.py、README.md。隱藏的工作流程可用 GitHub 的 Create new file，檔名填 `.github/workflows/refresh.yml`，內容完整複製本壓縮檔內的 refresh-workflow.txt。原本的 pink-pit-stop repository 可繼續使用。
2. Settings → Pages → Build and deployment → Source 選 GitHub Actions。
3. Actions → Refresh and publish → Run workflow。成功後 Pages 設定會顯示網站 URL。
4. iPhone 用 Safari 開啟該 URL，分享 → 加入主畫面。

每半小時排程背景更新（GitHub 排程可能延後、公開 repo 60 天無活動可能停用），網頁開啟時也會刷新。來源失敗會保留上一份資料並顯示狀態。新聞以標題和原文連結呈現，Pokémon GO 官方新聞由 Google News 索引取得，可能有遺漏或延遲。活動原文仍以官方公告為準；活動細節目前只顯示資料源提供的結構化欄位及原文連結，沒有自動翻譯。F1 分站時間取 Jolpica，未公告不猜測；12 月優先取次年賽程。收藏保存在個別瀏覽器，沒有跨裝置同步。行事曆匯出不是推播；正式背景推播、賽中即時遙測、車手社群貼文與中文 AI 摘要尚未實作。

## 資料來源
Leek Duck / ScrapedDuck（使用需免費、無廣告並標明來源）：https://github.com/bigfoott/ScrapedDuck
F1 官方賽程：https://www.formula1.com/en/racing/2027
Jolpica：https://api.jolpi.ca/docs/
F1 官方 RSS、Motorsport.com RSS、Google News Pokémon GO 官網索引。

未經官方贊助或授權背書。本專案的外部 API 實際連線與 GitHub Pages 部署需在有網路的環境驗證。

## 2.0 外觀
主畫面圖示使用第二款夢幻版 icon.png；開啟網頁時短暫顯示第三款競速版 welcome.png，亦可直接點進入情報站。
