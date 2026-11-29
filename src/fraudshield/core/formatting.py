"""Display formatting shared by UI, reports and CLI (no Streamlit import)."""
from __future__ import annotations


def format_inr(amount: float, decimals: int = 0) -> str:
    """Rupees with Indian digit grouping: 1234567.5 → '₹12,34,568' (decimals=0)."""
    if amount is None:
        return "—"
    sign = "-" if amount < 0 else ""
    text = f"{abs(amount):.{decimals}f}"
    whole, _, frac = text.partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    return f"{sign}₹{whole}" + (f".{frac}" if frac else "")


def format_inr_compact(amount: float) -> str:
    """Short rupee amounts for KPI tiles: '₹1.25 Cr', '₹4.30 L', '₹12,345'."""
    if amount is None:
        return "—"
    a = abs(amount)
    sign = "-" if amount < 0 else ""
    if a >= 1e7:
        return f"{sign}₹{a / 1e7:,.2f} Cr"
    if a >= 1e5:
        return f"{sign}₹{a / 1e5:.2f} L"
    return format_inr(amount)
