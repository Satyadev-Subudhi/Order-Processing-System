# order_app/main.py
from __future__ import annotations

import argparse

from models import AppConfig
from parser import OrderParser
from calculator import OrderProcessor
from reporter import ReportWriter
from error_logger import ErrorLogger


def buildArgParser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Order processing app: parse pipe-delimited orders and generate per-customer invoice summaries."
    )
    parser.add_argument("--input", default="text_files/orders.txt", help="Path to input orders file.")
    parser.add_argument("--output", default="text_files/summary.txt", help="Path to output summary report file.")
    parser.add_argument("--errors", default="text_files/logs.txt", help="Path to error log file for malformed lines.")
    return parser


def main() -> int:
    args = buildArgParser().parse_args()

    cfg = AppConfig()

    parser = OrderParser(cfg)
    processor = OrderProcessor(cfg)
    writer = ReportWriter(cfg)

    try:
        with ErrorLogger(args.errors) as error_logger:
            parse_result = parser.parseFile(args.input, error_logger)

        summaries = processor.buildCustomerSummaries(parse_result.orders)
        grand_total = processor.computeGrandTotals(summaries)

        writer.writeReport(args.output, summaries, grand_total)

        print("Processing complete.")
        print(f"  Input:  {args.input}")
        print(f"  Output: {args.output}")
        print(f"  Errors: {args.errors}")
        print(f"  Lines processed (non-empty): {parse_result.total_lines}")
        print(f"  Valid orders: {parse_result.valid_lines}")
        print(f"  Malformed lines logged: {parse_result.error_lines}")
        return 0

    except FileNotFoundError:
        print(f"Input error: file not found -> {args.input}")
        return 1

    except PermissionError as e:
        print(f"Permission error: {e}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())