"""Core data cleaning, deduplication, and price-change monitoring utilities."""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class ProductRecord:
    sku: str
    name: str
    category: str
    price_twd: int
    stock: int


def parse_twd_price(raw: str | int | float) -> int:
    """Normalize messy TWD currency strings like 'NT$ 1,280元' into an integer."""
    if isinstance(raw, (int, float)):
        return int(round(raw))
    digits = re.sub(r"[^\d.]", "", str(raw))
    if not digits:
        raise ValueError(f"Unable to parse price from: {raw!r}")
    return int(round(float(digits)))


def clean_catalog_csv(csv_path: Path) -> list[ProductRecord]:
    """Read a raw supplier CSV, normalize prices/whitespace, and deduplicate by SKU."""
    seen: dict[str, ProductRecord] = {}
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sku = (row.get("sku") or "").strip().upper()
            name = (row.get("name") or "").strip()
            if not sku or not name:
                continue
            category = (row.get("category") or "未分類").strip()
            price_twd = parse_twd_price(row.get("price", 0))
            stock = max(0, int(str(row.get("stock", "0")).strip() or 0))
            seen[sku] = ProductRecord(
                sku=sku,
                name=name,
                category=category,
                price_twd=price_twd,
                stock=stock,
            )
    return sorted(seen.values(), key=lambda r: (r.category, r.sku))


def detect_price_changes(
    previous: Iterable[ProductRecord],
    current: Iterable[ProductRecord],
    threshold_pct: float = 5.0,
) -> list[dict[str, object]]:
    """Return items whose price moved by at least threshold_pct between snapshots."""
    prev_map = {r.sku: r for r in previous}
    alerts: list[dict[str, object]] = []
    for item in current:
        old = prev_map.get(item.sku)
        if not old or old.price_twd <= 0:
            continue
        diff = item.price_twd - old.price_twd
        pct = round((diff / old.price_twd) * 100.0, 2)
        if abs(pct) >= threshold_pct:
            alerts.append(
                {
                    "sku": item.sku,
                    "name": item.name,
                    "old_price": old.price_twd,
                    "new_price": item.price_twd,
                    "change_pct": pct,
                }
            )
    return alerts


def generate_markdown_summary(
    records: list[ProductRecord],
    alerts: list[dict[str, object]],
) -> str:
    """Generate a clean Traditional Chinese operational summary report in Markdown."""
    total_value = sum(r.price_twd * r.stock for r in records)
    low_stock = [r for r in records if r.stock <= 5]

    lines = [
        "# 商品庫存與價格監控日報",
        "",
        f"- 有效商品品項：**{len(records)}** 項",
        f"- 庫存總估值：**NT${total_value:,}**",
        f"- 低庫存預警（≤ 5 件）：**{len(low_stock)}** 項",
        f"- 價格異動通知：**{len(alerts)}** 項",
        "",
    ]
    if alerts:
        lines.append("## 價格異動明細")
        lines.append("| SKU | 品名 | 原價 | 新價 | 變動幅度 |")
        lines.append("| :--- | :--- | ---: | ---: | ---: |")
        for a in alerts:
            lines.append(
                f"| {a['sku']} | {a['name']} | NT${a['old_price']:,} | "
                f"NT${a['new_price']:,} | {a['change_pct']:+.2f}% |"
            )
        lines.append("")
    if low_stock:
        lines.append("## 低庫存待補貨清單")
        for r in low_stock:
            lines.append(f"- `{r.sku}` {r.name}（剩餘 {r.stock} 件）")
        lines.append("")
    return "\n".join(lines)
