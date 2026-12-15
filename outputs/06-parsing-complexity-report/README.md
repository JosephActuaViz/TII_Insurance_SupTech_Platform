---
author: Joseph Jiang
company: ActuaViz Co., Ltd.
copyright: © 2026 ActuaViz Co., Ltd.
---

# 小額終身壽險費率表解析複雜度比較分析報告

- 報告：`parsing-complexity-comparison-report.docx`
- 實測程式（Python）：
  - `rate_parser.py`：解析引擎＋全部範本（公司 17、商品 14、版本 12）；對 POC 全部 236 份費率表執行三輪解析，最終 236 份、104,890 格全部與 POC 分析結果（SWL_RATE）一致
  - `locate.py`：依 SWL_RATE 數值反向定位費率格（任務 4 使用）
  - `analyze.py`：量測版面特徵，並執行簡易逐行解析（A）與表格擷取（B）
  - `template_parser.py`：範本式解析器，含 17 家專屬範本（D）及固定範本（C）
  - `case_list.txt`：17 家案例之保發中心商品編號
- 執行方式：將 `POC/data/tii_review.db.js` 解碼為 SQLite 後，設定環境變數 `TII_DB` 指向該檔，再執行 `python rate_parser.py`（全部費率表）或 `python template_parser.py`（17 家最新版本之方法比較）。

---

Author: Joseph Jiang · ActuaViz Co., Ltd. · © 2026
