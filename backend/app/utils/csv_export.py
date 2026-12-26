import csv
import io
from flask import Response


def csv_response(filename: str, headers: list[str], rows: list[list]) -> Response:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        safe_row = []
        for cell in row:
            s = "" if cell is None else str(cell)
            # Prevent CSV formula injection in Excel/Sheets
            if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
                s = "'" + s
            safe_row.append(s)
        writer.writerow(safe_row)

    output = buf.getvalue()
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
