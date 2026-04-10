# order_app/report_writer.py
from __future__ import annotations

from decimal import Decimal
from typing import TextIO

from models import AppConfig, CustomerSummaries, CustomerSummary, format_money


class ReportWriter:
    """
    Writes the customer summary report to an output file.

    Requirements covered:
    - Properly formatted columns (fixed width)
    - Grand total row at the bottom
    - No customer sorting (keeps insertion order of summaries dict)
    """

    def __init__(self, cfg: AppConfig):
        self._cfg = cfg

        # Fixed-width column sizes (simple + readable)
        self._col_customer = 24
        self._col_orders = 8
        self._col_items = 10
        self._col_money = 16

    def writeReport(
        self,
        output_path: str,
        summaries: CustomerSummaries,
        grand_total: CustomerSummary
    ) -> None:
        """
        Writes report to output_path.

        Raises:
            PermissionError if output cannot be written.
        """
        with open(output_path, "w", encoding="utf-8") as fh:
            self._writeHeader(fh)
            self._writeBody(fh, summaries)
            self._writeGrandTotal(fh, grand_total)

    # -------------------------
    # Internal write helpers
    # -------------------------

    def _writeHeader(self, fh: TextIO) -> None:
        fh.write(
            f"{'Customer':<{self._col_customer}}"
            f"{'Orders':>{self._col_orders}}"
            f"{'Items':>{self._col_items}}"
            f"{'Gross(USD)':>{self._col_money}}"
            f"{'Discount(USD)':>{self._col_money}}"
            f"{'Net(USD)':>{self._col_money}}\n"
        )
        fh.write("-" * (self._col_customer + self._col_orders + self._col_items + self._col_money * 3) + "\n")

    def _writeBody(self, fh: TextIO, summaries: CustomerSummaries) -> None:
        for summary in summaries.values():
            fh.write(self._formatRow(summary) + "\n")

    def _writeGrandTotal(self, fh: TextIO, grand_total: CustomerSummary) -> None:
        fh.write("-" * (self._col_customer + self._col_orders + self._col_items + self._col_money * 3) + "\n")
        fh.write(self._formatRow(grand_total, label_override="GRAND TOTAL") + "\n")

    def _formatRow(self, summary: CustomerSummary, label_override: str | None = None) -> str:
        customer_label = label_override if label_override is not None else summary.customer_name

        # Truncate long customer names to keep alignment stable
        customer_label = customer_label[: self._col_customer]

        return (
            f"{customer_label:<{self._col_customer}}"
            f"{summary.number_of_orders:>{self._col_orders}}"
            f"{summary.total_items:>{self._col_items}}"
            f"{format_money(summary.gross_total, self._cfg):>{self._col_money}}"
            f"{format_money(summary.discount_total, self._cfg):>{self._col_money}}"
            f"{format_money(summary.net_total, self._cfg):>{self._col_money}}"
        )