"""Read documents into located pieces of text: PDF pages, CSV rows and sheet rows."""

import csv
import re
from pathlib import Path

import openpyxl
from pypdf import PdfReader

Documents = dict[str, dict[str, str]]  # file name -> location -> text


def join_cells(cells) -> str:
    def show(value) -> str:
        if isinstance(value, float):
            if value.is_integer():
                value = int(value)
            elif re.fullmatch(r"[1-9]\d{0,2}\.\d{3}", str(value)):
                value = f"{value}0"  # 1.125 would read as one thousand one hundred and twenty-five
        return "" if value is None else str(value)

    return " | ".join(show(cell) for cell in cells)


def read_document(path: Path) -> dict[str, str]:
    if path.suffix == ".pdf":
        pages = PdfReader(path).pages
        return {f"page {n}": page.extract_text() for n, page in enumerate(pages, 1)}
    if path.suffix == ".csv":
        with path.open(newline="", encoding="utf-8") as handle:
            first = handle.readline()
            handle.seek(0)
            delimiter = ";" if first.count(";") > first.count(",") else ","
            rows = csv.reader(handle, delimiter=delimiter)
            return {f"row {n}": join_cells(row) for n, row in enumerate(rows, 1)}
    if path.suffix == ".xlsx":
        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            return {
                f"{sheet.title}!row {n}": join_cells(row)
                for sheet in book.worksheets
                for n, row in enumerate(sheet.iter_rows(values_only=True), 1)
            }
        finally:
            book.close()
    raise ValueError(f"unsupported document type: {path.name}")


def read_documents(folder: Path, problems: list[str] | None = None) -> Documents:
    """All documents of a folder. With `problems`, a bad file is named there and skipped."""
    documents = {}
    for path in sorted(folder.iterdir()):
        try:
            documents[path.name] = read_document(path)
        except Exception as error:  # parsers raise many unrelated types
            if problems is None:
                raise
            problems.append(f"{path.name}: {type(error).__name__}: {error}")
    return documents


def _squash(text: str) -> str:
    return " ".join(text.split())


def contains(documents: Documents, document: str, location: str, quote: str) -> bool:
    """Is the quote really in that place? Differences in whitespace do not matter."""
    text = documents.get(document, {}).get(location)
    return bool(quote.strip()) and text is not None and _squash(quote) in _squash(text)
