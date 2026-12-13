# Change Log: v2 (2026-12-13)

## What changed

- 新增 repo 根目錄 `task_manager_server.py`：Python 標準函式庫本機 server（僅 `127.0.0.1`），提供頁面並以 `GET/PUT /api/tasks` 讀寫 `tasks.json`（atomic write、外部變動以 409 衝突偵測、擋其他網站的跨站寫入）。
- 新增 `open-task-manager.bat`：點兩下即啟動 server 並自動開啟 `task-prompt-manager.html`；server 已在執行時只開頁面。
- `task-prompt-manager.html`：偵測到由 server 提供時進入「自動連結」模式，直接讀寫 `tasks.json`，隱藏「📂 連結」按鈕，每 5 秒與視窗取得焦點時自動重新載入。以 file:// 開啟時仍沿用 File System Access API。

## Why it changed

瀏覽器安全機制不允許網頁在未經使用者操作下自動存取本機檔案，導致任務只存進 localStorage、沒寫入 `tasks.json`。改由本機 server 代為讀寫，即可不用每次手動連結與授權。

## Impact

- 之後請用 `open-task-manager.bat` 開啟頁面，使用期間保持 server 視窗開著。
- 第一次以新方式開啟時，若 `tasks.json` 為空而瀏覽器已有任務，會自動移轉進 `tasks.json`（同一個網址來源才看得到舊的 localStorage；見 Migration notes）。

## Migration notes

- localStorage 依網址來源分開保存：先前以 file:// 開啟時存在瀏覽器的任務，在 `http://127.0.0.1:8765` 看不到。請先用舊方式開啟頁面按「⬇ 匯出」，再到新頁面按「⬆ 匯入」；或在舊頁面按「📂 連結 tasks.json」寫入檔案。
