# Order Processing System

A modular Python application for processing pipe-delimited order records, validating input data, calculating discounts, aggregating customer-level totals, and generating structured invoice summaries.

The project is designed with software-engineering practices such as **separation of concerns, input validation, defensive error handling, structured logging, precise financial calculations, command-line configuration, and automated testing**.

---

## Overview

The application reads raw order records from a text file and processes them through the following stages:

```text
Input File
    │
    ▼
┌───────────────────┐
│   Order Parser    │
│ Validation &      │
│ Error Detection   │
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│  Order Processor  │
│ Totals & Discount │
│   Aggregation     │
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│   Report Writer   │
│ Customer Summary  │
│  + Grand Total    │
└─────────┬─────────┘
          │
          ▼
     Summary File

Malformed records
          │
          ▼
     Error Log
```

---

## Key Features

### Input Validation

The parser validates every non-empty order record before it enters the processing pipeline.

Validation includes:

* Correct number of fields
* Non-empty required fields
* Unique order IDs
* Positive integer quantities
* Positive decimal unit prices
* Valid `YYYY-MM-DD` dates

Malformed records are rejected and written to the error log rather than terminating the entire processing run.

### Order Processing

For every valid order, the system calculates:

* Gross line total
* Applicable discount
* Net line total

Orders are then aggregated by customer.

### Discount Rule

A **10% discount** is applied when an individual order line has a gross value **strictly greater than USD 500.00**.

Therefore:

```text
$500.00  → No discount
$500.01  → 10% discount
```

### Customer Aggregation

For each customer, the application generates:

* Number of orders
* Total items
* Gross total
* Total discount
* Net total

A final **GRAND TOTAL** is generated across all valid customers.

### Financial Precision

The application uses Python's `Decimal` type instead of floating-point arithmetic for monetary calculations.

Values are rounded to two decimal places using `ROUND_HALF_UP`, helping avoid common floating-point precision issues in financial calculations.

### Error Logging

Malformed records are written to a pipe-delimited error log containing:

```text
<line_number>|<reason>|<raw_input>
```

This makes invalid input easy to inspect and troubleshoot without losing the original record.

### Automated Testing

The repository includes a pytest-based test suite covering:

* File handling
* Input parsing
* Whitespace handling
* Invalid field counts
* Empty fields
* Duplicate order IDs
* Invalid quantities
* Invalid prices
* Invalid dates
* Discount boundaries
* Customer aggregation
* Grand totals
* Report generation
* Empty input files

The current test suite contains **25 tests**, all of which pass.

---

## Project Structure

```text
Order-Processing-System/
│
├── main.py
├── models.py
├── parser.py
├── calculator.py
├── reporter.py
├── error_logger.py
├── unit_test.py
│
└── text_files/
    ├── orders.txt
    ├── summary.txt
    └── logs.txt
```

### Module Responsibilities

| Module            | Responsibility                                          |
| ----------------- | ------------------------------------------------------- |
| `main.py`         | Application entry point and CLI argument handling       |
| `models.py`       | Domain models and application configuration             |
| `parser.py`       | Input parsing and validation                            |
| `calculator.py`   | Order calculations, discounts, and customer aggregation |
| `reporter.py`     | Generates the customer summary report                   |
| `error_logger.py` | Logs malformed input records                            |
| `unit_test.py`    | Automated tests for application behavior                |

---

## Input Format

Orders are stored as pipe-delimited records:

```text
OrderID|CustomerName|ProductName|Quantity|UnitPrice|OrderDate
```

Example:

```text
ORD001|John Smith|Laptop|1|999.99|2024-03-15
```

The expected fields are:

| Field          | Description                        |
| -------------- | ---------------------------------- |
| `OrderID`      | Unique identifier for the order    |
| `CustomerName` | Customer associated with the order |
| `ProductName`  | Product being ordered              |
| `Quantity`     | Positive integer                   |
| `UnitPrice`    | Positive decimal value             |
| `OrderDate`    | Date in `YYYY-MM-DD` format        |

---

## Example Input

The repository includes a sample input file at:

```text
text_files/orders.txt
```

Example:

```text
ORD001|John Smith|Laptop|1|999.99|2024-03-15
ORD002|John Smith|Mouse|3|25.50|2024-03-16
ORD003|John Smith|Monitor|1|199.99|2024-03-18
```

The sample file also contains deliberately malformed records to demonstrate validation and error logging.

---

## Output

The generated report contains customer-level totals:

```text
Customer                  Orders     Items      Gross(USD)   Discount(USD)        Net(USD)
------------------------------------------------------------------------------------------
John Smith                     4         6         1776.48          100.00         1676.48
Alice Johnson                  4         7         1618.88          129.90         1488.98
Bob Lee                        3         4          719.98            0.00          719.98
Priya Kumar                    3         4          658.97           54.90          604.07
Chen Wei                       3         6          790.99           65.00          725.99
------------------------------------------------------------------------------------------
GRAND TOTAL                   17        27         5565.30          349.80         5215.50
```

The default output file is:

```text
text_files/summary.txt
```

Malformed input records are written to:

```text
text_files/logs.txt
```

---

## Requirements

* Python 3.10+
* `pytest` for running the test suite

The application itself primarily uses Python's standard library.

---

## Installation

Clone the repository:

```bash
git clone https://github.com/Satyadev-Subudhi/Order-Processing-System.git
cd Order-Processing-System
```

Create and activate a virtual environment:

### Windows

```bash
python -m venv venv
venv\Scripts\activate
```

### macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
```

Install the testing dependency:

```bash
pip install pytest
```

---

## Running the Application

The application provides configurable command-line arguments for the input, output, and error-log files.

Run with the default paths:

```bash
python main.py
```

Equivalent default configuration:

```text
Input:  text_files/orders.txt
Output: text_files/summary.txt
Errors: text_files/logs.txt
```

Custom files can be provided using:

```bash
python main.py \
    --input path/to/orders.txt \
    --output path/to/summary.txt \
    --errors path/to/logs.txt
```

After successful processing, the application reports:

* Input file
* Output file
* Error log
* Number of non-empty lines processed
* Number of valid orders
* Number of malformed records

---

## Running Tests

The project uses `pytest` for automated testing.

Run the complete test suite:

```bash
python -m pytest -q
```

Expected result for the current repository:

```text
25 passed
```

You can also run the test module directly:

```bash
pytest unit_test.py
```

---

## Error Handling

The application is designed to continue processing valid records even when malformed records are encountered.

Examples of invalid records include:

```text
ORD018|Customer|USB Cable|-2|9.99|2024-03-10
```

```text
ORD020|Customer|Keyboard|two|49.99|2024-03-10
```

```text
ORD022|Customer|Mouse|1|19.99|2024/03/10
```

Instead of stopping the entire process, these records are logged with their line number, reason for rejection, and original content.

Example:

```text
28|Invalid quantity (must be positive): -2|ORD018|NegQty Customer|USB Cable|-2|9.99|2024-03-10
```

---

## Design & Engineering Practices

The project intentionally separates responsibilities across independent modules.

### Separation of Concerns

* Parsing and validation are handled by `OrderParser`
* Business calculations are handled by `OrderProcessor`
* Report generation is handled by `ReportWriter`
* Error logging is handled by `ErrorLogger`
* Domain models and configuration are defined in `models.py`

This reduces coupling between components and makes individual modules easier to test and maintain.

### Configuration-Driven Business Rules

Application-level rules such as:

* Input delimiter
* Expected field count
* Date format
* Discount rate
* Discount threshold
* Monetary precision

are centralized in `AppConfig`.

This makes business rules easier to change without modifying processing logic.

### Precise Monetary Calculations

`Decimal` is used for currency calculations rather than binary floating-point values.

```python
Decimal("500.01")
```

This ensures monetary values are calculated and rounded predictably.

### Testable Components

Core functionality is implemented through independent classes and methods, allowing the parser, processor, report writer, and logger to be tested in isolation.

---

## Testing Strategy

Tests are organized around application behavior rather than implementation details.

The suite verifies both normal and failure paths, including:

```text
Valid input
    │
    ├── Parsing
    ├── Validation
    ├── Calculation
    ├── Aggregation
    └── Reporting

Invalid input
    │
    ├── Detection
    ├── Error classification
    └── Error logging
```

Boundary behavior is also explicitly tested, including the discount threshold:

```text
500.00 → 0% discount
500.01 → 10% discount
```
---

## Author

**Satyadev Subudhi**

Computer Science Engineering, IIT Palakkad

[GitHub](https://github.com/Satyadev-Subudhi)

[LinkedIn](https://www.linkedin.com/in/satyadev-subudhi-365325244/)
