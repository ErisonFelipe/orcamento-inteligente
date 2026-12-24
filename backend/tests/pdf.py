"""Gera PDFs simples, com texto em posições escolhidas, para testar a leitura."""


def make_pdf(*pages: list[tuple[float, float, str]]) -> bytes:
    """Cada página é uma lista de (x, y a partir do topo, texto), em Courier 8."""
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", "", "<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>"]
    kids = []
    for page in pages:
        text = "".join(
            f"BT /F1 8 Tf {x} {842 - y} Td ({t.replace('(', chr(92) + '(').replace(')', chr(92) + ')')}) Tj ET\n"
            for x, y, t in page
        )
        size = len(text.encode("cp1252"))
        objects.append(f"<< /Length {size} >>\nstream\n{text}endstream")
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents {len(objects)} 0 R"
            " /Resources << /Font << /F1 3 0 R >> >> >>"
        )
        kids.append(f"{len(objects)} 0 R")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"

    result, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(result))
        result += f"{number} 0 obj\n{body}\nendobj\n".encode("cp1252")
    xref = len(result)
    result += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    result += b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets)
    return result + f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()


def table(*rows: tuple[str, ...], columns: tuple[float, ...], top: float = 60, step: float = 14):
    """Uma linha por tupla; textos vazios são pulados."""
    return [
        (x, top + step * i, text)
        for i, row in enumerate(rows) for x, text in zip(columns, row) if text
    ]
