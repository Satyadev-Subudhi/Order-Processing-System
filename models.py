# order_app/models.py
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Dict
from decimal import Decimal, ROUND_HALF_UP


@dataclass(frozen=True)
class AppConfig:
    """
    Central configuration for business rules and parsing.
    Keeping these in one place so formatting changes are easy later.
    """
    delimiter: str = "|"
    expected_fields: int = 6
    date_format: str = "%Y-%m-%d"

    discount_rate: Decimal = Decimal("0.10")        
    discount_threshold: Decimal = Decimal("500.00") 

    money_quantum: Decimal = Decimal("0.01")        


@dataclass(frozen=True)
class Order:
    """
    Represents one valid order line from the input file.
    """
    order_id: str
    customer_name: str
    product_name: str
    quantity: int
    unit_price: Decimal
    order_date: date


@dataclass(frozen=True)
class LineAmounts:
    """
    Money amounts derived from a single order line.
    """
    line_total: Decimal
    discount: Decimal
    net_total: Decimal


@dataclass
class CustomerSummary:
    """
    Aggregated totals per customer (grouped by customer_name exactly as provided).
    """
    customer_name: str
    number_of_orders: int = 0
    total_items: int = 0
    gross_total: Decimal = Decimal("0.00")
    discount_total: Decimal = Decimal("0.00")
    net_total: Decimal = Decimal("0.00")


# Convenience type alias for summaries map (customer_name -> summary)
CustomerSummaries = Dict[str, CustomerSummary]

def quantize_money(value: Decimal, cfg: AppConfig) -> Decimal:
    """
    Round monetary values to 2 decimal places.

    Using Decimal + ROUND_HALF_UP to avoid float rounding issues
    that can slightly distort invoice totals (e.g., 0.1 + 0.2 problem).
    This mimics how financial systems typically round currency.
    """
    return value.quantize(cfg.money_quantum, rounding=ROUND_HALF_UP)


def format_money(value: Decimal, cfg: AppConfig) -> str:
    """
    Format a Decimal to a fixed two-decimal string after quantization.

    We call quantize_money first to ensure formatting does not mask
    intermediate rounding differences; this preserves transparency in logs.
    """
    value = quantize_money(value, cfg)
    return f"{value:.2f}"