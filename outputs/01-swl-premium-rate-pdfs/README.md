---
author: Joseph Jiang
company: ActuaViz Co., Ltd.
copyright: © 2026 ActuaViz Co., Ltd.
---

# 小額終身壽險費率表 PDF（Small Whole Life Premium Rate PDFs）

- 來源（Source）：`POC/data/tii_review.db.js` 內嵌 SQLite 的 `SWL_PREMIUM_FORM` 表（原始費率表 PDF），商品資訊取自 `SWL_SOURCE`。
- 檔名規則：`pdfs/<tii_code>.pdf`；原始檔名為 `<tii_code>-C.pdf`（見 `index.csv` 的 `original_rate_file`）。
- 數量：236 份商品（含各次部分變更版本），17 家保險公司；其中 42 份 `close_date` 為空（資料庫中未記錄停售日）。
- 檔案內容為各保險公司原始文件，未做任何修改。
- 完整清單：`index.csv`（UTF-8 with BOM，可直接用 Excel 開啟）。

| 公司代號 | 份數 |
|---|---|
| 201 | 14 |
| 202 | 22 |
| 203 | 5 |
| 204 | 18 |
| 205 | 26 |
| 206 | 13 |
| 208 | 10 |
| 209 | 21 |
| 211 | 13 |
| 216 | 13 |
| 217 | 15 |
| 220 | 15 |
| 221 | 19 |
| 222 | 7 |
| 261 | 10 |
| 264 | 12 |
| 267 | 3 |

---

Author: Joseph Jiang · ActuaViz Co., Ltd. · © 2026
