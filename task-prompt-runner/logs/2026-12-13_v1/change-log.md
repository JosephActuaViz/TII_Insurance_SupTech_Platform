# Change Log: v1 (2026-12-13)

## What changed

- 在 repo 根目錄建立 `task-prompt-runner/` skill：`SKILL.md`、`SKILL.html`。
- 新增 `scripts/tasks_tool.py`：`list`、`show`、`start`、`complete`、`fail`、`validate`。
- 新增 `references/tasks-schema.md`：`tasks.json` 欄位與狀態規則。
- `task-prompt-manager.html` 改為以 repo 根目錄的 `tasks.json` 為資料來源（File System Access API），視窗取得焦點時自動偵測並重新載入；新增產出檔案 `outputs` 連結顯示。

## Why it changed

原本任務只存在瀏覽器 localStorage，AI 無法讀取或寫回。改以 `tasks.json` 作為唯一資料來源後，人在 HTML 編輯、AI 透過 git 同步執行並寫回結果，形成完整循環。

## Impact

- 使用者需在 Edge / Chrome 中按一次「📂 連結 tasks.json」並授權讀寫；之後重新開啟頁面時可能需再點一次授權。
- 首次連結時，若 `tasks.json` 為空而瀏覽器已有任務，會自動移轉進 `tasks.json`。

## Migration notes

- 無既有版本，不需移轉。
