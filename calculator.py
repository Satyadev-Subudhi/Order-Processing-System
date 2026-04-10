# order_app/processor.py
from __future__ import annotations

from decimal import Decimal
from typing import Dict

from models import (
    AppConfig,
    Order,
    LineAmounts,
    CustomerSummary,
    CustomerSummaries,
    quantize_money
)


class OrderProcessor:
    """
    Responsible for:
    - Calculating line totals
    - Applying discount rule
    - Aggregating orders by customer
    - Producing customer-level summaries
    """

    def __init__(self, cfg: AppConfig):
        self._cfg = cfg


    def computeLineAmounts(self, order: Order) -> LineAmounts:
        """Returns gross, discount, and net amounts for one order line."""

        line_total = Decimal(order.quantity) * order.unit_price
        line_total = quantize_money(line_total, self._cfg)

        discount = Decimal("0.00")

        if line_total > self._cfg.discount_threshold:
            discount = line_total * self._cfg.discount_rate
            discount = quantize_money(discount, self._cfg)

        net_total = quantize_money(line_total - discount, self._cfg)

        return LineAmounts(
            line_total=line_total,
            discount=discount,
            net_total=net_total,
        )
    

    def buildCustomerSummaries(self, orders: list[Order]) -> CustomerSummaries:
        """
        Group valid orders by customer_name (exact match, no normalization),
        and compute aggregated totals.
        Returns:
            Dict[str, CustomerSummary]
        """

        summaries: CustomerSummaries = {}

        for order in orders:
            if order.customer_name not in summaries:
                summaries[order.customer_name] = CustomerSummary(customer_name=order.customer_name)

            summary = summaries[order.customer_name]
            amounts = self.computeLineAmounts(order)

            summary.number_of_orders += 1
            summary.total_items += order.quantity

            summary.gross_total = quantize_money(summary.gross_total + amounts.line_total,self._cfg)

            summary.discount_total = quantize_money(summary.discount_total + amounts.discount,self._cfg)

            summary.net_total = quantize_money(summary.net_total + amounts.net_total,self._cfg)

        return summaries


    def computeGrandTotals(self, summaries: CustomerSummaries) -> CustomerSummary:
        """
        Compute overall totals across all customers.
        Returns a CustomerSummary object labeled as 'GRAND TOTAL'.
        """

        grand = CustomerSummary(customer_name="GRAND TOTAL")

        for summary in summaries.values():
            grand.number_of_orders += summary.number_of_orders
            grand.total_items += summary.total_items

            grand.gross_total = quantize_money(grand.gross_total + summary.gross_total,self._cfg)

            grand.discount_total = quantize_money(grand.discount_total + summary.discount_total,self._cfg)

            grand.net_total = quantize_money(grand.net_total + summary.net_total,self._cfg)

        return grand