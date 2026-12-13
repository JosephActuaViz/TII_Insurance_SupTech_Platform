# tasks.json Schema

`tasks.json` 位於 repo 根目錄，是 `task-prompt-manager.html` 與 `task-prompt-runner` skill 共用的唯一資料來源。

## 檔案格式

- UTF-8、2 空格縮排、檔尾換行（方便 `git diff`）。
- 頂層物件：

```json
{
  "version": 1,
  "updatedAt": "2026-12-13T10:30:00.000Z",
  "tasks": [ /* Task 物件 */ ]
}
```

## Task 物件

| 欄位 | 型態 | 必填 | 說明 |
|---|---|---|---|
| `id` | string | ✅ | 唯一識別碼，由 HTML 產生（例如 `tm4k2p9x1a2b`），不可修改 |
| `no` | number | ✅ | 任務編號，顯示為 `#01`；不可重新編號 |
| `name` | string | ✅ | 任務名稱 |
| `desc` | string | | 任務說明 |
| `prompt` | string | ✅ | 完整提示詞 |
| `info` | string | | 預期回傳：必要資訊 Required Info |
| `fields` | string | | 預期回傳：資料欄位 Data Fields（常用 `｜` 分隔） |
| `format` | string | | 預期回傳：輸出格式 Output Format |
| `result` | string | | 任務結果回傳內容（Markdown） |
| `outputs` | string[] | | 產出檔案的 repo 相對路徑，例如 `outputs/03-early-warning-rules/rules.md` |
| `status` | string | ✅ | `pending`（⚪ 未執行）、`awaiting`（🟠 待回傳）、`completed`（🟢 已完成） |
| `createdAt` | string \| null | | 建立時間，ISO-8601 UTC（`...Z`） |
| `copiedAt` | string \| null | | 首次複製提示詞或開始執行的時間 |
| `completedAt` | string \| null | | 完成時間；非 completed 時為 `null` |
| `updatedAt` | string | | 最後更新時間 |

## 狀態規則

| 動作 | 狀態變化 |
|---|---|
| 新增任務 | → `pending` |
| 複製提示詞／`tasks_tool.py start` | `pending` → `awaiting` |
| 儲存結果／`tasks_tool.py complete` | → `completed`（`result` 不可為空） |
| 執行失敗／`tasks_tool.py fail` | → `awaiting`，失敗原因附加在 `result` |
| 清除結果 | `completed` → `awaiting` |

## HTML 排序與顯示

- 未完成任務置頂（`awaiting` 在前，再來 `pending`，依 `no` 排序）。
- 已完成任務置底、預設收合，依 `completedAt` 由新到舊。
- `outputs` 會在結果區塊下方顯示為可點擊的相對連結。
