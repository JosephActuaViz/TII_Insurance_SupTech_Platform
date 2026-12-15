---
author: Joseph Jiang
company: ActuaViz Co., Ltd.
copyright: © 2026 ActuaViz Co., Ltd.
---

# 壽險欄位設計圖示（Life Field Mapping Sample）

- 案例：中國人壽全民小額終身壽險（`205131MZ1A00823A11D10000000`，原始版本），原始費率表取自 `SWL_PREMIUM_FORM`。
- 圖示：`life-field-mapping-sample.png`。左半部是原始費率表 PDF，以 ①–⑦ 標示數值位置；右半部列出對應的資料表欄位與實際資料庫值。
- 欄位定義依 `technical-references/table-schema-and-field-design.docx` 第四章。

| # | 費率表位置 | 對應欄位 | 值 |
|---|---|---|---|
| 1 | 標題商品名稱 | `SWL_SOURCE.doc_name` | 中國人壽全民小額終身壽險 |
| 2 | 「年繳保險費率表」 | `SWL_RATE.premium`（定義：年繳總保費） | — |
| 3 | 男性／女性 | `SWL_RATE.gender` | M／F |
| 4 | 保額：1萬元 | `SWL_SOURCE.prem_unit`、`prem_unit_type` | 10000、保額 |
| 5 | 6年期…20年期 | `SWL_RATE.pay_term` | 6、10、15、20 |
| 6 | 年齡欄 | `SWL_RATE.issue_age` | 0–82 |
| 7 | 費率格 | `SWL_RATE.premium` | 320（F、6 年期、0 歲） |

費率表上沒有印出的欄位：`tii_code`、`rate_file`（取自 PDF 檔名）；`company_code`、`version_no`（取自 tii_code）；`sale_date`、`close_date`、`currency`（取自商品清單及商品變數）；`scenario`（無繳費情境區分，存為空字串）。

**驗證**：本頁 584 個費率格與 `SWL_RATE` 中該版本的 584 筆資料逐格比對，全部一致。

---

Author: Joseph Jiang · ActuaViz Co., Ltd. · © 2026
