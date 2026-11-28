# core/utils/excel_helper.py — Centralized Excel styling helpers
import io
from fastapi.responses import StreamingResponse
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

HDR_FILL = "1E3A5F"
ALT_FILL = "F0F4F8"

def sh(ws, row_num, cols):
    fill = PatternFill("solid", fgColor=HDR_FILL)
    font = Font(color="FFFFFF", bold=True, size=10)
    for c, val in enumerate(cols, 1):
        cell = ws.cell(row=row_num, column=c, value=val)
        cell.fill = fill; cell.font = font
        cell.alignment = Alignment(horizontal="center", wrap_text=True)

def sd(ws, row_num, vals, alt=False):
    fill = PatternFill("solid", fgColor=ALT_FILL if alt else "FFFFFF")
    thin = Side(style="thin", color="D1D5DB")
    brd  = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c, val in enumerate(vals, 1):
        cell = ws.cell(row=row_num, column=c, value=val)
        cell.fill = fill; cell.border = brd
        cell.alignment = Alignment(horizontal="left", wrap_text=False)
        if isinstance(val, str):
            cell.number_format = '@'

def aw(ws, extra=4, cap=45):
    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=0)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + extra, cap)

def info_sheet(wb, lines):
    ws = wb.create_sheet("Petunjuk")
    for i, line in enumerate(lines, 1):
        cell = ws.cell(row=i, column=1, value=line)
        if i == 1: cell.font = Font(bold=True, size=12)
        elif line.startswith("•") or line.startswith("*"): cell.font = Font(bold=True)
    ws.column_dimensions["A"].width = 70
    return ws

def buf_response(wb, filename):
    buf = io.BytesIO(); wb.save(buf); buf.seek(0)
    return StreamingResponse(buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"})
