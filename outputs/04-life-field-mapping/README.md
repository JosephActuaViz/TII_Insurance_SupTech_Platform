---
author: Joseph Jiang
company: ActuaViz Co., Ltd.
copyright: © 2026 ActuaViz Co., Ltd.
---

# 壽險欄位設計圖示（Life Field Mapping）

案例：中國人壽全民小額終身壽險（`205131MZ1A00823A11D10000000`，原始版本）。每張資料表各一張圖：左邊是原始費率表 PDF（上方加註 PDF 檔名），右邊逐欄列出欄位代碼、欄位名稱、本案例值，以及在 PDF 上的位置或資料來源。

- **有編號**的欄位：數值印在 PDF 或檔名上，左圖以相同編號標示位置。
- **無編號（—）**的欄位：費率表上沒有印出，圖中說明資料來源。

| 檔案 | 資料表 | 重點 |
|---|---|---|
| `00-overview.png` | 總覽 | 費率表上 7 個主要位置與欄位的對應 |
| `01-swl-source.png` | SWL_SOURCE 資料來源資訊表 | 13 欄；tii_code、公司代碼、版本序號取自檔名，保費單位取自「保額：1萬元」 |
| `02-swl-rate.png` | SWL_RATE 保險費率明細表 | 5 欄複合主鍵逐一對應性別、年期、年齡；584 格逐格驗證一致 |
| `03-swl-premium-form.png` | SWL_PREMIUM_FORM 原始費率表檔案表 | 整份 PDF 原檔，附檔案大小與 SHA-256 雜湊值 |
| `04-insurer.png` | INSURER 保險公司表 | 代碼 205；標題「中國人壽」為 former_name |
| `05-pricing-basis.png` | PRICING_BASIS 定價基礎表 | 依銷售日 2017-03-27 對應第 1 期（2.25%、第五回生命表） |
| `06-life-table.png` | LIFE_TABLE 生命表主檔 | 查找路徑：sale_date → PRICING_BASIS → 5th |
| `07-life-table-q.png` | LIFE_TABLE_Q 生命表死亡率明細表 | 以性別＋年齡對應費率表，附死亡率範例 |
| `08-swl-rule.png` | SWL_RULE 規範條文表 | 規則 181（年齡＋年期 ≤ 90）、180（年期 ≥ 6）讀取的費率格 |
| `09-swl-issue.png` | SWL_ISSUE 匯入檢查紀錄表 | 同系列名稱不一致（中國人壽→凱基人壽）之提醒 |

欄位定義依 `technical-references/table-schema-and-field-design.docx` 第三、四章。

---

Author: Joseph Jiang · ActuaViz Co., Ltd. · © 2026
