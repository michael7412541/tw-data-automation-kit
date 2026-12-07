# Taiwan Data Automation Kit (Python)

專為台灣電商、批發與中小企業打造的 **Python 資料清理、價格異動監控與自動日報產生工具箱**。純 Python 標準函式庫實作，免安裝龐大相依套件即可在 Windows / Linux 排程執行。

## 核心功能

- **髒資料清洗與正規化**：自動處理台灣常見匯出格式（UTF-8 BOM、`NT$ 1,280元` 幣別字串、空白列與重複 SKU 去重）。
- **價格波動偵測**：比對前後兩期快照，依自訂百分比門檻（預設 ±5%）產出異動預警清單。
- **低庫存與營運日報**：自動計算庫存總估值並輸出 Markdown 日報（可直接串接 LINE Notify / Email / Slack 推播）。

## 執行測試

```bash
python -m unittest discover -s tests -v
```

## 授權

MIT License
