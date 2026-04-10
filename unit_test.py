import builtins
from decimal import Decimal
from datetime import date
import pytest

from models import AppConfig, Order
from parser import OrderParser
from calculator import OrderProcessor
from reporter import ReportWriter
from error_logger import ErrorLogger


# -------------------------
# Helpers
# -------------------------

def write_text(path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def read_text(path) -> str:
    return path.read_text(encoding="utf-8")


# -------------------------
# Fixtures
# -------------------------

@pytest.fixture
def cfg() -> AppConfig:
    return AppConfig()


@pytest.fixture
def parser(cfg: AppConfig) -> OrderParser:
    return OrderParser(cfg)


@pytest.fixture
def processor(cfg: AppConfig) -> OrderProcessor:
    return OrderProcessor(cfg)


@pytest.fixture
def writer(cfg: AppConfig) -> ReportWriter:
    return ReportWriter(cfg)


# -------------------------
# Parser tests
# -------------------------

def test_parse_file_not_found_raises_filenotfound(parser, tmp_path):
    input_path = tmp_path / "missing.txt"
    error_path = tmp_path / "logs.txt"

    with ErrorLogger(str(error_path)) as logger:
        with pytest.raises(FileNotFoundError):
            parser.parseFile(str(input_path), logger)


def test_parse_ignores_blank_lines(parser, tmp_path):
    input_path = tmp_path / "orders.txt"
    error_path = tmp_path / "logs.txt"

    # two blank lines + one valid order
    content = "\n\nORD001|John Smith|Laptop|1|999.99|2024-03-15\n\n"
    write_text(input_path, content)

    with ErrorLogger(str(error_path)) as logger:
        result = parser.parseFile(str(input_path), logger)

    assert result.total_lines == 1
    assert result.valid_lines == 1
    assert result.error_lines == 0
    assert len(result.orders) == 1


def test_parse_strips_whitespace(parser, tmp_path):
    input_path = tmp_path / "orders.txt"
    error_path = tmp_path / "logs.txt"

    content = "  ORD001 |  John Smith  | Laptop  | 1 | 999.99 | 2024-03-15  \n"
    write_text(input_path, content)

    with ErrorLogger(str(error_path)) as logger:
        result = parser.parseFile(str(input_path), logger)

    o = result.orders[0]
    assert o.order_id == "ORD001"
    assert o.customer_name == "John Smith"
    assert o.product_name == "Laptop"
    assert o.quantity == 1
    assert o.unit_price == Decimal("999.99")
    assert o.order_date == date(2024, 3, 15)


@pytest.mark.parametrize(
    "bad_line,reason_contains",
    [
        # wrong field count
        ("ORD001|John Smith|Laptop|1|999.99\n", "Wrong field count"),
        ("ORD001|John|Smith|Laptop|1|999.99|2024-03-15|EXTRA\n", "Wrong field count"),

        # empty fields
        ("ORD001||Laptop|1|999.99|2024-03-15\n", "Empty field value"),
        ("ORD001|John Smith||1|999.99|2024-03-15\n", "Empty field value"),
        ("ORD001|John Smith|Laptop||999.99|2024-03-15\n", "Empty field value"),

        # quantity parsing
        ("ORD001|John Smith|Laptop|two|999.99|2024-03-15\n", "Invalid quantity"),
        ("ORD001|John Smith|Laptop|2.5|999.99|2024-03-15\n", "Invalid quantity"),

        # quantity business rule
        ("ORD001|John Smith|Laptop|-1|999.99|2024-03-15\n", "must be positive"),
        ("ORD001|John Smith|Laptop|0|999.99|2024-03-15\n", "must be positive"),

        # unit price parsing
        ("ORD001|John Smith|Laptop|1|USD9.99|2024-03-15\n", "Invalid unit price"),
        ("ORD001|John Smith|Laptop|1|9,99|2024-03-15\n", "Invalid unit price"),

        # unit price business rule
        ("ORD001|John Smith|Laptop|1|-5.00|2024-03-15\n", "must be positive"),
        ("ORD001|John Smith|Laptop|1|0|2024-03-15\n", "must be positive"),

        # invalid date format
        ("ORD001|John Smith|Laptop|1|999.99|2024/03/15\n", "Invalid date format"),
        ("ORD001|John Smith|Laptop|1|999.99|2024-02-30\n", "Invalid date format"),
    ],
)
def test_malformed_lines_logged(parser, tmp_path, bad_line, reason_contains):
    input_path = tmp_path / "orders.txt"
    error_path = tmp_path / "logs.txt"
    write_text(input_path, bad_line)

    with ErrorLogger(str(error_path)) as logger:
        result = parser.parseFile(str(input_path), logger)

    assert result.total_lines == 1
    assert result.valid_lines == 0
    assert result.error_lines == 1

    logs = read_text(error_path)
    assert "1|" in logs  # line number present
    assert reason_contains in logs
    assert bad_line.strip() in logs


def test_duplicate_order_id_logged(parser, tmp_path):
    input_path = tmp_path / "orders.txt"
    error_path = tmp_path / "logs.txt"

    content = (
        "ORD001|John Smith|Laptop|1|999.99|2024-03-15\n"
        "ORD001|John Smith|Mouse|1|25.50|2024-03-16\n"
    )
    write_text(input_path, content)

    with ErrorLogger(str(error_path)) as logger:
        result = parser.parseFile(str(input_path), logger)

    assert result.total_lines == 2
    assert result.valid_lines == 1
    assert result.error_lines == 1

    logs = read_text(error_path)
    assert "Duplicate OrderID: ORD001" in logs



# -------------------------
# Processor tests (discount + aggregation)
# -------------------------

def test_discount_boundary_exactly_500_no_discount(cfg, processor):
    o = Order(
        order_id="ORDX",
        customer_name="Alice",
        product_name="Gift Card",
        quantity=1,
        unit_price=Decimal("500.00"),
        order_date=date(2024, 3, 15),
    )
    amounts = processor.computeLineAmounts(o)
    assert amounts.line_total == Decimal("500.00")
    assert amounts.discount == Decimal("0.00")
    assert amounts.net_total == Decimal("500.00")


def test_discount_strictly_over_500_applies(cfg, processor):
    o = Order(
        order_id="ORDY",
        customer_name="Alice",
        product_name="SSD",
        quantity=1,
        unit_price=Decimal("500.01"),
        order_date=date(2024, 3, 15),
    )
    amounts = processor.computeLineAmounts(o)
    assert amounts.line_total == Decimal("500.01")
    # 10% of 500.01 = 50.001 -> rounds to 50.00 with HALF_UP at 2dp
    assert amounts.discount == Decimal("50.00")
    assert amounts.net_total == Decimal("450.01")


def test_build_customer_summaries_groups_exact_names(processor):
    orders = [
        Order("O1", "John Smith", "A", 2, Decimal("10.00"), date(2024, 3, 1)),
        Order("O2", "John Smith", "B", 1, Decimal("20.00"), date(2024, 3, 2)),
        Order("O3", "Alice", "C", 3, Decimal("5.00"), date(2024, 3, 3)),
    ]
    summaries = processor.buildCustomerSummaries(orders)

    assert set(summaries.keys()) == {"John Smith", "Alice"}

    john = summaries["John Smith"]
    assert john.number_of_orders == 2
    assert john.total_items == 3
    assert john.gross_total == Decimal("40.00")
    assert john.discount_total == Decimal("0.00")
    assert john.net_total == Decimal("40.00")

    alice = summaries["Alice"]
    assert alice.number_of_orders == 1
    assert alice.total_items == 3
    assert alice.gross_total == Decimal("15.00")
    assert alice.net_total == Decimal("15.00")


def test_compute_grand_totals(processor):
    orders = [
        Order("O1", "A", "X", 1, Decimal("100.00"), date(2024, 3, 1)),
        Order("O2", "B", "Y", 2, Decimal("50.00"), date(2024, 3, 2)),
    ]
    summaries = processor.buildCustomerSummaries(orders)
    grand = processor.computeGrandTotals(summaries)

    assert grand.customer_name == "GRAND TOTAL"
    assert grand.number_of_orders == 2
    assert grand.total_items == 3
    assert grand.gross_total == Decimal("200.00")
    assert grand.discount_total == Decimal("0.00")
    assert grand.net_total == Decimal("200.00")


# -------------------------
# Report writer tests
# -------------------------

def test_write_report_contains_header_and_grand_total(tmp_path, cfg, writer, processor):
    output_path = tmp_path / "summary.txt"

    orders = [
        Order("O1", "Alice", "X", 1, Decimal("100.00"), date(2024, 3, 1)),
        Order("O2", "Bob", "Y", 1, Decimal("600.00"), date(2024, 3, 2)),  # discount applies
    ]
    summaries = processor.buildCustomerSummaries(orders)
    grand = processor.computeGrandTotals(summaries)

    writer.writeReport(str(output_path), summaries, grand)

    text = read_text(output_path)
    assert "Customer" in text
    assert "Gross(USD)" in text
    assert "Discount(USD)" in text
    assert "Net(USD)" in text
    assert "GRAND TOTAL" in text

    # Make sure both customers appear somewhere
    assert "Alice" in text
    assert "Bob" in text


# -------------------------
# empty file test
# -------------------------

def test_empty_file_produces_report_with_grand_total_only(tmp_path, cfg, parser, processor, writer):
    input_path = tmp_path / "orders.txt"
    error_path = tmp_path / "logs.txt"
    output_path = tmp_path / "summary.txt"

    write_text(input_path, "")  # empty file

    with ErrorLogger(str(error_path)) as logger:
        result = parser.parseFile(str(input_path), logger)

    assert result.total_lines == 0
    assert result.valid_lines == 0
    assert result.error_lines == 0

    summaries = processor.buildCustomerSummaries(result.orders)
    grand = processor.computeGrandTotals(summaries)
    writer.writeReport(str(output_path), summaries, grand)

    out = read_text(output_path)
    assert "Customer" in out
    assert "GRAND TOTAL" in out