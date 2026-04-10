# order_app/parser.py
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import List, Optional, Set, Tuple

from models import AppConfig, Order
from error_logger import ErrorLogger


@dataclass(frozen=True)
class ParseResult:
    """
    Result container for parsing:
    - orders: list of valid parsed orders
    - total_lines: total non-empty lines processed
    - valid_lines: count of valid orders produced
    - error_lines: count of lines logged to the error file
    """
    orders: List[Order]
    total_lines: int
    valid_lines: int
    error_lines: int


class OrderParser:
    """
    Parses a pipe-delimited input file into Order objects.
    """

    def __init__(self, cfg: AppConfig):
        self._cfg = cfg

    def parseFile(self, input_path: str, error_logger: ErrorLogger) -> ParseResult:
        """
        Parse the entire file at input_path, logging malformed lines.
        Raises:
            FileNotFoundError, PermissionError (let main/app handle clean messaging)
        """
        orders: List[Order] = []
        seen_order_ids: Set[str] = set()

        total_lines = 0
        valid_lines = 0
        error_lines = 0

        with open(input_path, "r", encoding="utf-8") as fh:
            for line_no, raw_line in enumerate(fh, start=1):
                if not raw_line.strip():
                    # Ignore blank lines
                    continue

                total_lines += 1
                order = self._parseLine(line_no, raw_line, error_logger, seen_order_ids)
                if order is None:
                    error_lines += 1
                    continue

                orders.append(order)
                valid_lines += 1

        return ParseResult(
            orders=orders,
            total_lines=total_lines,
            valid_lines=valid_lines,
            error_lines=error_lines,
        )

    def _parseLine(
        self,
        line_no: int,
        raw_line: str,
        error_logger: ErrorLogger,
        seen_order_ids: Set[str],
    ) -> Optional[Order]:
        """
        Parse a single raw line into an Order or return None if malformed.
        """
        parts = [p.strip() for p in raw_line.split(self._cfg.delimiter)]

        if len(parts) != self._cfg.expected_fields:
            error_logger.log(line_no, raw_line, f"Wrong field count (expected {self._cfg.expected_fields}, got {len(parts)})")
            return None

        order_id, customer_name, product_name, qty_str, price_str, date_str = parts

        if not order_id or not customer_name or not product_name or not qty_str or not price_str or not date_str:
            error_logger.log(line_no, raw_line, "Empty field value")
            return None

        if order_id in seen_order_ids:
            error_logger.log(line_no, raw_line, f"Duplicate OrderID: {order_id}")
            return None
        seen_order_ids.add(order_id)

        quantity = self._parseQuantity(qty_str, line_no, raw_line, error_logger)
        if quantity is None:
            return None

        unit_price = self._parseUnitPrice(price_str, line_no, raw_line, error_logger)
        if unit_price is None:
            return None

        order_date = self._parseOrderDate(date_str, line_no, raw_line, error_logger)
        if order_date is None:
            return None

        return Order(
            order_id=order_id,
            customer_name=customer_name,
            product_name=product_name,
            quantity=quantity,
            unit_price=unit_price,
            order_date=order_date,
        )

    def _parseQuantity(
        self,
        qty_str: str,
        line_no: int,
        raw_line: str,
        error_logger: ErrorLogger
    ) -> Optional[int]:
        """
        Quantity must be an integer > 0.
        """
        try:
            quantity = int(qty_str)
        except ValueError:
            error_logger.log(line_no, raw_line, f"Invalid quantity (not an integer): {qty_str}")
            return None

        if quantity <= 0:
            error_logger.log(line_no, raw_line, f"Invalid quantity (must be positive): {quantity}")
            return None

        return quantity

    def _parseUnitPrice(
        self,
        price_str: str,
        line_no: int,
        raw_line: str,
        error_logger: ErrorLogger
    ) -> Optional[Decimal]:
        """
        Unit price must be a Decimal > 0.
        """
        try:
            unit_price = Decimal(price_str)
        except (InvalidOperation, ValueError):
            error_logger.log(line_no, raw_line, f"Invalid unit price (not a number): {price_str}")
            return None

        if unit_price <= 0:
            error_logger.log(line_no, raw_line, f"Invalid unit price (must be positive): {price_str}")
            return None

        return unit_price

    def _parseOrderDate(
        self,
        date_str: str,
        line_no: int,
        raw_line: str,
        error_logger: ErrorLogger
    ):
        """
        Date must match cfg.date_format (YYYY-MM-DD).
        """
        try:
            return datetime.strptime(date_str, self._cfg.date_format).date()
        except ValueError:
            error_logger.log(line_no, raw_line, f"Invalid date format: {date_str}")
            return None