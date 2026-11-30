# AIRE
### Archive Integrity & Recovery Engine

AIRE is an open-source research prototype for auditing email archives and comparing multiple MBOX archive copies to identify missing messages, duplicate records, and content differences.

The project is designed to support archive integrity research, with an initial research focus on historical mailing-list archives, including Bitcoin-dev.

## Key Features

- MBOX Archive Auditing
- Message-ID Analysis
- Duplicate Detection using SHA-256
- Cross-Archive Comparison
- Content Consistency Checks
- MIME Body Extraction
- Common Email Encoding Handling
- Structured JSON Reports

## Project Status

**Current stage: Prototype / Research**

AIRE is under active development. Its current test suite uses synthetic MBOX archives and validates core auditing, comparison, and message-body extraction behavior.

Real-world archive validation and broader compatibility testing are still needed.

## Requirements

- Python 3.9 or later
- Python standard library

No external Python packages are currently required.

## Project Structure

    AIRE/
    ├── src/
    │   ├── audit.py
    │   ├── compare.py
    │   └── message_content.py
    ├── tests/
    │   └── test_aire.py
    ├── data/
    ├── reports/
    ├── .gitignore
    ├── LICENSE
    ├── README.md
    └── requirements.txt

## Usage

Run commands from the project root directory.

### 1. Audit an MBOX archive

    python3 src/audit.py path/to/archive.mbox

The audit report is written to `reports/audit_report.json`.

The audit includes:
- Total message count
- Missing Message-ID headers
- Duplicate Message-ID values
- Duplicate raw message fingerprints
- Duplicate message-body fingerprints

### 2. Compare two MBOX archives

    python3 src/compare.py path/to/archive_a.mbox path/to/archive_b.mbox

The comparison report is written to `reports/comparison_report.json`.

The comparison identifies:
- Messages found only in archive A
- Messages found only in archive B
- Matching Message-IDs with matching bodies
- Matching Message-IDs with different bodies
- Message occurrence-count differences by Message-ID
- Body occurrence-count differences across archives, including messages without Message-ID headers
- Duplicate Message-IDs in each archive
- Potential body matches among messages without Message-ID headers

### 3. Run the test suite

    python3 -m unittest discover -s tests -v

The tests create temporary synthetic MBOX archives and do not require external datasets.

## How It Works

AIRE uses several complementary checks:

1. Reads messages from MBOX archives.
2. Extracts message identifiers and message bodies.
3. Calculates SHA-256 fingerprints.
4. Detects missing identifiers and duplicate records.
5. Compares message identifiers and body fingerprints across archives.
6. Compares body fingerprint occurrence counts across both archives, including messages without Message-ID headers.
7. Produces JSON reports for inspection.

## Current Limitations

- AIRE currently focuses on MBOX archives.
- MIME body extraction supports common plain-text and HTML cases but is not a complete implementation of every MIME structure.
- Body normalization is limited; different formatting or whitespace may affect comparisons.
- Matching body hashes are candidates for investigation, not proof that two messages are identical in every respect.
- Missing Message-ID matches are based on body fingerprints and should be reviewed manually.
- The current test suite uses synthetic data; successful tests do not establish results on real-world mailing-list archives.
- Automated recovery or reconstruction of deleted messages and legacy URLs is not currently implemented.

## Research Direction

The initial research direction is to investigate archive consistency across independent copies of historical mailing-list archives, including Bitcoin-dev.

AIRE aims to provide reproducible integrity checks and comparison reports that can help researchers investigate archive discrepancies.

## License

AIRE is released under the MIT License. See LICENSE for details.

## Author

**Mohammed Ibrahim Ghaban**

GitHub: https://github.com/Mhmda1998
