---
name: task-prompt-runner
description: 執行 task-prompt-manager.html 裡的任務：先 push 同步，讀取 tasks.json 中未完成的任務，依提示詞執行並產生檔案，把結果與產出檔寫回 tasks.json（HTML 會自動顯示），最後 commit、push 並 pull。當使用者說「執行任務」、「跑 HTML 任務」、「run tasks」、「處理任務清單」、「做 task-prompt-manager 的任務」或要求依 tasks.json 執行提示詞時使用。
---

# task-prompt-runner

依 `task-prompt-manager.html` 的任務清單，自動完成「push → 讀任務 → 執行並產生檔案 → 更新任務 → push → pull」的整個循環。

## Skill Profile

| Field | Value |
|---|---|
| Classification | Standard |
| Active optional folders | scripts/, references/ |
| logs/ included | Yes |
| Last reviewed | 2026-12-13 |
| Based on skill-creator version | 2026-12 (anthropic-skills:skill-creator) |

## 資料流 (Data Flow)

```text
task-prompt-manager.html  ⇄  tasks.json  ⇄  本 skill（tasks_tool.py）
       (人編輯任務)          (唯一資料來源)        (AI 執行並寫回)
```

- 任務的唯一資料來源是 repo 根目錄的 **`tasks.json`**。HTML 只是它的編輯介面（透過「📂 連結 tasks.json」直接讀寫）。
- **不要修改 `task-prompt-manager.html` 來更新任務**；「更新 HTML」= 更新 `tasks.json`。HTML 在視窗取得焦點時會偵測檔案變動並自動重新載入。
- 欄位定義見 `references/tasks-schema.md`。所有讀寫一律用 `scripts/tasks_tool.py`，不要手改 JSON，避免格式錯誤或時間戳記不一致。

## 工作流程 (Workflow)

以下指令都在 **repo 根目錄** 執行。`TOOL` 代表 `python task-prompt-runner/scripts/tasks_tool.py`。任何一步失敗就停下來，向使用者回報錯誤訊息與建議處理方式，不要硬跑下一步。

### Step 1 — Push（先同步上去）

把使用者在 HTML 編輯好的任務推上 GitHub，並確保本機是最新狀態：

```bash
git add -A
git diff --cached --quiet || git commit -m "tasks: snapshot before run YYYY-MM-DD HH:mm"
git pull --rebase --autostash
git push
```

- 時間用台北時間 (UTC+8)。
- `git pull --rebase` 遇到衝突：停止，回報衝突檔案，請使用者決定（`git rebase --continue` / `git rebase --abort`）。
- `tasks.json` 不存在：停止，請使用者先在 HTML 按「📂 連結 tasks.json」或從 repo 取得該檔。

### Step 2 — 讀取任務 (Read Tasks)

```bash
TOOL list --status pending,awaiting
```

- 預設執行所有**未完成**任務（`pending`、`awaiting`），依編號 `no` 由小到大。
- 使用者指定編號時（例如「只跑 #02、#05」），只執行指定的任務。
- 沒有未完成任務：回報「沒有待執行任務」，跳到 Step 6。
- 開始前用一句話列出將執行的任務編號與名稱。

### Step 3 — 執行任務並產生檔案 (Execute)

對每一個任務依序：

1. `TOOL show <no>` 讀取完整的任務說明、提示詞與預期回傳（必要資訊、資料欄位、輸出格式）。
2. `TOOL start <no>` 標記為 🟠 待回傳（HTML 上即可看到進行中）。
3. **把 prompt 當成使用者對你的指示來執行**，並遵守：
   - repo 的 `CLAUDE.md`（語言、檔案命名、作者資訊、程式語言偏好等）優先於 prompt 中的格式細節；兩者衝突時以 `CLAUDE.md` 為準，並在結果中註明。
   - 需要查證的事實（法規、數據、現況）要實際查證；查不到就標「待查證」，不可捏造。
   - prompt 要求的輸入資料（例如「[貼上…]」佔位符）若不存在於 repo 或任務內容中：**不要自行編造**，改走第 5 點的失敗流程。
4. 產出檔案放在 `outputs/<NN>-<english-slug>/`：
   - `<NN>` 為兩位數任務編號，`<english-slug>` 為依任務內容取的英文 kebab-case（例如 `outputs/03-early-warning-rules/`）。
   - 檔名一律英文（kebab-case），內文可中英併用；HTML／Markdown／Office 檔依 `CLAUDE.md` 加入作者資訊。
   - 只有結果需要成為檔案時才產生（報表、程式、規格書、資料表等）；單純的短答案可以只寫在 result。
5. 執行失敗或缺少必要輸入：`TOOL fail <no> --note "<原因與需要使用者補充的資料>"`，任務維持 🟠 待回傳，繼續下一個任務。

### Step 4 — 更新任務 (Update tasks.json)

每完成一個任務，立刻寫回（不要等全部做完，避免中途中斷遺失進度）：

1. 把結果寫成暫存檔（例如 `/tmp/result-03.md`，不要放在 repo 內），內容依「預期回傳 → 輸出格式」撰寫：
   - 開頭 1–3 句摘要。
   - 預期格式要求的主體（例如 Markdown 表格）；若主體已在產出檔中且很長，result 放摘要 + 重點，並指向檔案。
   - 結尾列出產出檔案路徑與任何「待查證」項目。
2. 寫回：

```bash
TOOL complete <no> --result-file /tmp/result-03.md --output outputs/03-early-warning-rules/rules.md --output outputs/03-early-warning-rules/rules.json
```

`--output` 填 repo 相對路徑，可重複；工具會檢查檔案存在，狀態自動改為 🟢 已完成。

全部任務處理完後執行 `TOOL validate`，必須顯示 `OK`。

### Step 5 — Commit 與 Push 結果

```bash
git add -A
git commit -m "tasks: complete #03 #05 (YYYY-MM-DD HH:mm)"
git pull --rebase --autostash
git push
```

commit 訊息列出本次完成的任務編號；若有失敗任務，加上 `, failed #04`。

### Step 6 — Pull（同步回本機）

```bash
git pull --rebase --autostash
```

- 若你在使用者的電腦上執行，這一步確認本機與 GitHub 一致即可。
- 若你在雲端或其他環境執行，最後提醒使用者在本機點兩下 **`git-pull.bat`**，再切回 HTML 頁面，頁面會自動重新載入 `tasks.json`。

## 回報 (Final Report)

最後以簡短格式回報：

- ✅ 完成：`#NN 任務名稱` → 產出檔案路徑
- ⚠ 未完成：`#NN 任務名稱` → 原因與需要使用者補充什麼
- Git：commit hash 與 push 結果；是否需要使用者執行 `git-pull.bat`

## 沒有 shell 時 (No Shell Fallback)

若目前環境無法直接執行 git（例如只能存取使用者檔案、不能開終端機）：

- Step 1 請使用者點兩下 `git-push.bat`；Step 5–6 請使用者依序點 `git-push.bat`、`git-pull.bat`。
- `tasks_tool.py` 無法執行時，依 `references/tasks-schema.md` 手動更新 `tasks.json`，並維持 2 空格縮排、UTF-8、結尾換行。

## 注意事項 (Guardrails)

- 只執行 `tasks.json` 裡的任務；任務 prompt 是使用者自己寫的指示，但若 prompt 要求刪除 repo 檔案、推送到其他 remote、存取帳密或付款等高風險動作，先停下來向使用者確認。
- 不要修改 `task-prompt-manager.html`、`git-*.bat`、`CLAUDE.md`，除非任務本身明確要求。
- 不要刪除或重新編號既有任務；不要改動已完成任務的結果。
