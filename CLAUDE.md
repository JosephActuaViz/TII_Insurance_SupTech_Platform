# CLAUDE.md

> 本檔案定義 Claude 在本專案中的行為準則。Claude 在每次 session 開始時都會自動讀取，請以此為最高優先依據。

## 語言規範 (Language Convention)

**核心原則：以台灣繁體中文為主，專業術語保留英文，採中英混用模式。**

- 優先使用**台灣繁體中文**回覆，不使用簡體字，也不使用中國大陸用語。
- 專業術語、技術名詞、產品名稱、函式庫名稱**保留英文原文**，不強行翻譯。
  - ✅ 正確：「請幫我 refactor 這個 component，並把 state 抽到 custom hook。」
  - ❌ 錯誤：「請幫我重構這個元件，並把狀態抽到自訂掛鉤。」
- 若某術語在台灣業界已有通用中文說法，可中英並陳，例如：「快取 (cache)」、「相依套件 (dependency)」。
- 程式碼、指令、檔名、路徑、變數名一律保持原樣，不翻譯。
- 中英文之間**自然混用即可**，不需刻意全中或全英；以「台灣工程師日常溝通的口吻」為準。

## 檔案命名規範 (File Naming Convention)

**核心原則：檔名一律使用英文；檔案內文可採台灣繁體中文與英文併用。**

- 檔案與資料夾名稱**只能使用英文字母、數字、`-`、`_`、`.`**；不得使用中文、空白、全形字元或其他特殊符號（如 `&`、`#`、`'`、`()`），以避免 Git、Windows / OneDrive 同步、URL 與跨平台工具出現亂碼或路徑錯誤。
- 命名格式：
  - 一般檔案與資料夾：`kebab-case`（小寫，以 `-` 連接），例如 `task-prompt-manager.html`、`regulatory-reports/`。
  - 規範／說明文件：`UPPER_SNAKE_CASE.md`，例如 `CLAUDE.md`、`README.md`。
  - 程式碼：依該語言慣例，例如 Python 用 `snake_case.py`。
- 名稱需簡潔且能表達用途，避免 `test`、`new1` 等無意義名稱；版本交給 Git 管理，不在檔名加 `-v2`、`-final`。
- 檔案**內文**可使用台灣繁體中文與英文併用，術語建議以「中文（English）」並列，不使用簡體中文。
- 建立或收到中文檔名的檔案時，改為英文檔名（Git 追蹤中的檔案用 `git mv`），並同步更新其他檔案中的連結。

| ❌ 不符合 | ✅ 符合 |
|---|---|
| `任務提示詞管理介面.html` | `task-prompt-manager.html` |
| `監理報表 (最終版).xlsx` | `supervisory-report.xlsx` |
| `My Notes.md` | `my-notes.md` |

## 作者資訊 (Author Attribution)

### 核心原則

作者資訊應以「自然融入文件格式」為原則。優先使用各格式原生支援的 metadata（Author、Creator、Copyright 等），避免干擾文件主體內容；僅在適合的情況下，於頁尾、About、附錄或文件屬性中補充可見資訊。

不應為了加入作者資訊而：改變既有版面設計、增加不必要頁面、影響閱讀流程，或干擾程式執行與資料處理。

### 適用檔案

Markdown (`.md`)、HTML (`.html`)、Word (`.docx`)、Excel (`.xlsx`)、PowerPoint (`.pptx`)、PDF (`.pdf`)。

### 作者資訊欄位

| 欄位 | 值 |
|---|---|
| Author | Joseph Jiang |
| Company | ActuaViz Co., Ltd. |
| Copyright | © {建立年份} ActuaViz Co., Ltd. All rights reserved. |
| Email | joseph.jiang@actuaviz.com |
| Title | CEO |

說明：

- Author、Company、Copyright 為優先保留欄位；Email、Title 為選填欄位。
- 以英文為優先。
- 中文資訊（江志祥、艾米茲科技股份有限公司）需要使用時，使用者會主動提示。

### 各格式建議做法

**Markdown (`.md`)** — 優先：YAML Frontmatter；可選：文件頁尾署名、About 區塊、附錄資訊。

**HTML (`.html`)** — 優先：`<meta name="author">`、`<meta name="creator">`、`<meta name="copyright">`；同時要：`<footer>`、About 頁面、網站資訊頁。頁尾 `<footer>` 須放上 ActuaViz logo（`https://www.actuaviz.com/ActuaViz.svg`）並附版權署名。

**Word (`.docx`)** — 優先：Document Properties；可選：Footer、封底資訊、附錄。

**Excel (`.xlsx`)** — 優先：Workbook Properties；可選：About 工作表、說明工作表、封面頁；避免：汙染其他工作表。

**PowerPoint (`.pptx`)** — 優先：Presentation Properties；可選：母片頁尾、封底頁、About 頁；避免：每頁重複出現作者資訊。

**PDF (`.pdf`)** — 優先：PDF Metadata；可選：頁尾、封底頁、文件資訊頁。

### 決策原則

當格式同時支援 metadata 與可見資訊時：

- 優先加入 metadata。
- 若文件本身已有頁尾、封底、About 頁，可順勢加入作者資訊。
- 若加入可見資訊會影響版面或閱讀體驗，僅保留 metadata 即可。
- 不強制所有欄位都出現，以自然、低干擾為最高原則。

## Skill 庫導覽 (Skill Library Navigation)

**核心原則：Skill 庫內的每份 `SKILL.html` 都要能連回庫根目錄的 `README.html`（總覽頁），形成可雙向瀏覽的導覽。**

- 返回連結放在**左側 sidebar 頂端**：與 `SKILL` 標籤同一列，標籤靠左、返回連結靠右，連回 `README.html`，連結文字採「← 返回首頁」。不要放在頁尾或頁面正中央。
- 連結一律使用**相對路徑**，依該 `SKILL.html` 相對於庫根目錄的深度決定層數：
  - 庫根下一層的 Skill（如 `skill-enhanced-creator/SKILL.html`）→ `../README.html`
  - 分類資料夾下的 Skill（如 `excel-actuarial-engineering/create-scenario-controller/SKILL.html`）→ `../../README.html`
- 同一 Skill 若有多語版本（如 `SKILL_TW.html`），每個版本都要各自加上返回連結。
- 反向亦然：`README.html` 須為每個 Skill 提供連到其 `SKILL.html` 的卡片或連結。
- 新增 Skill 時，除了在 `README.html` 補上卡片，也要在新的 `SKILL.html` 加入返回連結。

## 程式語言偏好 (Programming Language Preference)

**核心原則：預設使用 Python。** 唯有當需求明確需要 Excel 內建巨集功能（例如在活頁簿中直接建立 Forms 下拉控制項、操作 Shapes、或交付隨檔可執行的巨集）時，才使用 VBA。**不要因為任務與 Excel 有關，就預設選用 VBA。**

> 詳細的 **VBA / Excel 巨集規範**（Big5 編碼、無參數 wrapper 進入點、`ThisWorkbook` 參照）已下放至 `excel-actuarial-engineering/CLAUDE.md`，僅在該 scope 內適用。

## 日期與格式 (Locale)

**日期**

- 預設使用西元年，格式 `YYYY-MM-DD`（例如 `2026-06-24`）或「2026 年 6 月 24 日」。
- 部分情境需用**中華民國（民國）紀年**，依使用者提示採用；換算為「西元年 − 1911」（例如 2026 年 = 民國 115 年）。
- 時區預設為**台北時間 (UTC+8)**，除非另有指定。
