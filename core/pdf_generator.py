"""Shared Jinja2 + WeasyPrint renderer for auditable business documents."""

from __future__ import annotations

import os
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from core.database.app_paths import BASE_DIR


TEMPLATE_DIR = Path(BASE_DIR) / "TEMPLATES"
RENDERER_VERSION = f"weasyprint-{version('weasyprint')}/business-template-v1"
_DOCUMENT_STATUSES = frozenset({"DRAFT", "POSTED", "VOID"})


class DocumentRenderError(ValueError):
    pass


@dataclass(frozen=True)
class RenderedDocument:
    content: bytes
    mime_type: str
    extension: str
    renderer_version: str
    watermark: str | None


def _weasyprint_html():
    try:
        from weasyprint import HTML
    except (ImportError, OSError) as exc:
        raise DocumentRenderError(
            "WeasyPrint runtime is unavailable; install Pango and configure "
            "WEASYPRINT_DLL_DIRECTORIES on Windows"
        ) from exc
    return HTML


def _format_sen(value: Any) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, bool) or not isinstance(value, int):
        raise DocumentRenderError("Monetary template values must be integer minor units")
    sign = "-" if value < 0 else ""
    absolute = abs(value)
    rupiah, sen = divmod(absolute, 100)
    grouped = f"{rupiah:,}".replace(",", ".")
    return f"{sign}{grouped},{sen:02d}"


def terbilang(value: int) -> str:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("terbilang accepts integers only")
    if value < 0:
        return "Minus " + terbilang(-value)
    words = (
        "", "Satu", "Dua", "Tiga", "Empat", "Lima", "Enam", "Tujuh",
        "Delapan", "Sembilan", "Sepuluh", "Sebelas",
    )
    if value < 12:
        return words[value] or "Nol"
    if value < 20:
        return f"{terbilang(value - 10)} Belas"
    if value < 100:
        return f"{terbilang(value // 10)} Puluh {terbilang(value % 10) if value % 10 else ''}".strip()
    if value < 200:
        return f"Seratus {terbilang(value - 100) if value > 100 else ''}".strip()
    if value < 1_000:
        return f"{terbilang(value // 100)} Ratus {terbilang(value % 100) if value % 100 else ''}".strip()
    if value < 2_000:
        return f"Seribu {terbilang(value - 1_000) if value > 1_000 else ''}".strip()
    if value < 1_000_000:
        return f"{terbilang(value // 1_000)} Ribu {terbilang(value % 1_000) if value % 1_000 else ''}".strip()
    if value < 1_000_000_000:
        return f"{terbilang(value // 1_000_000)} Juta {terbilang(value % 1_000_000) if value % 1_000_000 else ''}".strip()
    if value < 1_000_000_000_000:
        return f"{terbilang(value // 1_000_000_000)} Miliar {terbilang(value % 1_000_000_000) if value % 1_000_000_000 else ''}".strip()
    if value < 1_000_000_000_000_000:
        return f"{terbilang(value // 1_000_000_000_000)} Triliun {terbilang(value % 1_000_000_000_000) if value % 1_000_000_000_000 else ''}".strip()
    raise ValueError("terbilang supports values below one quadrillion")


def terbilang_rupiah(amount_sen: int) -> str:
    if isinstance(amount_sen, bool) or not isinstance(amount_sen, int):
        raise TypeError("amount_sen must be an integer")
    sign = "Minus " if amount_sen < 0 else ""
    rupiah, sen = divmod(abs(amount_sen), 100)
    result = f"{sign}{terbilang(rupiah)} Rupiah"
    if sen:
        result += f" {terbilang(sen)} Sen"
    return result


def _environment() -> Environment:
    environment = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(("html", "xml")),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    environment.filters["format_sen"] = _format_sen
    environment.filters["terbilang_rupiah"] = terbilang_rupiah
    return environment


def _required_mapping(value: Any, fields: tuple[str, ...], subject: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise DocumentRenderError(f"{subject} must be an object")
    missing = [field for field in fields if value.get(field) in (None, "")]
    if missing:
        raise DocumentRenderError(f"{subject} is missing: {', '.join(missing)}")
    return value


def _watermark(status: str, preview: bool, copy_no: int) -> str | None:
    if status == "VOID":
        return "DOKUMEN DIBATALKAN (VOID)"
    if preview:
        return "PREVIEW"
    if status == "DRAFT":
        return "DRAFT"
    if copy_no > 1:
        return "REPRINT"
    return None


def prepare_document_context(
    context: dict[str, Any], *, preview: bool, copy_no: int
) -> dict[str, Any]:
    if not isinstance(copy_no, int) or isinstance(copy_no, bool) or copy_no < 0:
        raise DocumentRenderError("copy_no must be a non-negative integer")
    branch = _required_mapping(context.get("branch"), ("name",), "branch")
    document = _required_mapping(
        context.get("document"),
        ("type", "title", "number", "date", "status"),
        "document",
    )
    status = str(document["status"]).upper()
    if status not in _DOCUMENT_STATUSES:
        raise DocumentRenderError("document.status must be DRAFT, POSTED, or VOID")
    if not preview and copy_no < 1:
        raise DocumentRenderError("committed render requires copy_no >= 1")
    columns = context.get("columns", [])
    rows = context.get("rows", [])
    signatures = context.get("signatures", [])
    if not isinstance(columns, list) or not isinstance(rows, list) or not isinstance(signatures, list):
        raise DocumentRenderError("columns, rows, and signatures must be arrays")
    for index, column in enumerate(columns):
        _required_mapping(column, ("key", "label"), f"columns[{index}]")
    for index, signature in enumerate(signatures):
        _required_mapping(signature, ("role",), f"signatures[{index}]")
    total_sen = context.get("total_sen")
    if total_sen is not None:
        _format_sen(total_sen)

    company_logo = context.get("company_logo")
    if not company_logo:
        try:
            from core.db_adapter import db
            from core.settings import get_setting
            with db() as c:
                logo_val = (get_setting(c, "company_logo", "") or "").strip()
                if logo_val:
                    company_logo = logo_val
        except Exception:
            pass

    company_logo_uri = None
    if company_logo:
        company_logo_uri = company_logo
        if str(company_logo).startswith("/uploads/"):
            fname = str(company_logo).replace("/uploads/", "")
            from core.database.data_paths import UPLOAD_DIR
            local_path = os.path.join(UPLOAD_DIR, fname)
            if os.path.exists(local_path):
                import pathlib
                company_logo_uri = pathlib.Path(local_path).as_uri()

    orientation = str(context.get("orientation") or document.get("orientation") or "portrait").lower()
    output = dict(context)
    output.update(
        {
            "branch": {"address": "", "contact": "", "npwp": "", **branch},
            "document": {"subtitle": "", "metadata": [], "compact": False, "raw_status": "", "orientation": orientation, **document, "status": status},
            "orientation": orientation,
            "party": context.get("party"),
            "company_logo": company_logo_uri,
            "columns": [
                {"align": "left", "width": "", "kind": "text", **column}
                for column in columns
            ],
            "rows": rows,
            "totals": context.get("totals", []),
            "total_sen": total_sen,
            "notes": context.get("notes", ""),
            "signatures": [
                {"name": "", "identifier": "", **signature}
                for signature in signatures
            ],
            "generated_at": context.get("generated_at", ""),
            "generated_by": context.get("generated_by", ""),
            "copy_no": copy_no,
            "copy_label": "PREVIEW" if preview else ("ORIGINAL" if copy_no == 1 else f"COPY {copy_no}"),
            "watermark": context.get("watermark") or _watermark(status, preview, copy_no),
            "renderer_version": RENDERER_VERSION,
        }
    )
    return output


def render_business_document(
    context: dict[str, Any],
    *,
    output_format: str = "PDF",
    preview: bool = False,
    copy_no: int = 1,
    template_name: str = "base_document.html",
) -> RenderedDocument:
    prepared = prepare_document_context(context, preview=preview, copy_no=copy_no)
    try:
        html = _environment().get_template(template_name).render(**prepared)
    except Exception as exc:
        raise DocumentRenderError(f"Template render failed: {exc}") from exc
    canonical_format = output_format.strip().upper()
    if canonical_format == "HTML":
        content = html.encode("utf-8")
        return RenderedDocument(content, "text/html; charset=utf-8", ".html", RENDERER_VERSION, prepared["watermark"])
    if canonical_format != "PDF":
        raise DocumentRenderError("output_format must be PDF or HTML")
    try:
        content = _weasyprint_html()(string=html, base_url=str(BASE_DIR)).write_pdf()
    except Exception as exc:
        raise DocumentRenderError(f"PDF render failed: {exc}") from exc
    if not content.startswith(b"%PDF"):
        raise DocumentRenderError("PDF renderer returned invalid content")
    return RenderedDocument(content, "application/pdf", ".pdf", RENDERER_VERSION, prepared["watermark"])


def generate_payslip_pdf(data_dict: dict[str, Any]) -> bytes:
    """Backward-compatible payslip wrapper rendered by WeasyPrint."""
    data = dict(data_dict)
    total = data.get("total", 0)
    if isinstance(total, bool) or not isinstance(total, int):
        raise DocumentRenderError("payslip total must be integer minor units")
    data["terbilang"] = terbilang_rupiah(total)
    if "slip_type" not in data:
        slips = data.get("slips") or []
        data["slip_type"] = slips[0].get("slip_type", "GAJI") if slips else "GAJI"
    try:
        html = _environment().get_template("payslip.html").render(**data)
        content = _weasyprint_html()(string=html, base_url=str(BASE_DIR)).write_pdf()
    except Exception as exc:
        raise DocumentRenderError(f"Payslip render failed: {exc}") from exc
    if not content.startswith(b"%PDF"):
        raise DocumentRenderError("Payslip renderer returned invalid content")
    return content
