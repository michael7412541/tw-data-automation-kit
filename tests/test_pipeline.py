"""Unit tests for the Taiwan SME data cleaning and price monitoring pipeline."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.pipeline import (
    ProductRecord,
    clean_catalog_csv,
    detect_price_changes,
    generate_markdown_summary,
    parse_twd_price,
)


class PipelineTests(unittest.TestCase):
    def test_parse_twd_price_handles_messy_formats(self) -> None:
        self.assertEqual(parse_twd_price("NT$ 1,280元"), 1280)
        self.assertEqual(parse_twd_price("$450.00"), 450)
        self.assertEqual(parse_twd_price(990), 990)
        with self.assertRaises(ValueError):
            parse_twd_price("議價")

    def test_clean_catalog_csv_deduplicates_and_normalizes(self) -> None:
        raw = (
            "sku,name,category,price,stock\n"
            "a001,不鏽鋼保溫瓶,生活用品,NT$ 680元,12\n"
            "a001,不鏽鋼保溫瓶(更新),生活用品,NT$ 650元,4\n"
            "b002,無線靜音滑鼠,3C周邊,$890,20\n"
            ",缺少SKU的髒資料,其他,100,1\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "raw.csv"
            p.write_text(raw, encoding="utf-8-sig")
            records = clean_catalog_csv(p)

        self.assertEqual(len(records), 2)
        self.assertEqual(records[0].sku, "B002")
        self.assertEqual(records[1].sku, "A001")
        self.assertEqual(records[1].price_twd, 650)
        self.assertEqual(records[1].stock, 4)

    def test_detect_price_changes_and_report_generation(self) -> None:
        prev = [ProductRecord("A001", "保溫瓶", "生活", 1000, 10)]
        curr = [ProductRecord("A001", "保溫瓶", "生活", 850, 3)]
        alerts = detect_price_changes(prev, curr, threshold_pct=5.0)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["change_pct"], -15.0)

        report = generate_markdown_summary(curr, alerts)
        self.assertIn("商品庫存與價格監控日報", report)
        self.assertIn("-15.00%", report)
        self.assertIn("低庫存待補貨清單", report)


if __name__ == "__main__":
    unittest.main()
