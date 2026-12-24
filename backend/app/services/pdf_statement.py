"""
Leitura de extratos de conta em PDF.

Cada banco desenha o PDF do seu jeito, então a leitura se apoia no que quase
todos têm em comum: uma linha por lançamento, com data e valor, e o saldo.
O saldo serve de prova: `Statement.matches_balance` diz se a soma fecha.
"""

import hashlib
import io
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

import pdfplumber
from pdfminer.pdfdocument import PDFPasswordIncorrect
from pdfplumber.utils.exceptions import PdfminerException

from app.models.transaction import TransactionType
from app.services.ofx import InvalidStatementError, Statement, StatementEntry

MAX_PAGES = 100
MONTHS = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
MONTH = "(?:" + "|".join(MONTHS) + r")[a-zç]*\.?"
DATE = re.compile(
    rf"(?:(?P<iso>\d{{4}}-\d{{2}}-\d{{2}})"
    rf"|(?P<d>\d{{1,2}})(?:/(?P<m>\d{{2}})(?:/(?P<y>\d{{4}}|\d{{2}}))?"
    rf"|\s+(?:de\s+)?(?P<mon>{MONTH})(?:\s+(?:de\s+)?(?P<y2>\d{{4}}))?))(?![\d/,.])",
    re.I,
)
WEEKDAY = r"(?:(?:segunda|ter[cç]a|quarta|quinta|sexta)(?:-feira)?|s[aá]bado|domingo)"
LEADING_DATE = re.compile(rf"^\s*(?:{WEEKDAY}\s*,?\s*)?{DATE.pattern}", re.I)
TIME = re.compile(r"^\s*(?:[-–|]|[àa]s)?\s*\d{2}[:h]\d{2}(?::\d{2})?\b")
AMOUNT = re.compile(
    r"(?<![\d.,/])(?P<s1>[-+−–]\s*)?(?:R\$\s*)?(?P<s2>[-+−–]\s*)?"
    r"(?P<n>\d{1,3}(?:\.\d{3})+,\d{2}|\d+,\d{2})(?![\d,%])(?P<s3>\s?(?:[-+](?!\S)|[CD]\b))?"
)
BALANCE = re.compile(r"\bsaldo\b", re.I)
OPENING = re.compile(r"\bsaldo\s+(?:anterior|inicial)\b", re.I)
SUMMARY = re.compile(r"^(?:sub)?total\b|\btotal\s+(?:de|dos|das)\b", re.I)
TOTAL_IN = re.compile(r"\btotal\s+(?:de|das)\s+(?:entradas|cr[eé]ditos)\b", re.I)
TOTAL_OUT = re.compile(r"\btotal\s+(?:de|das|dos)\s+(?:sa[ií]das|d[eé]bitos)\b", re.I)
WORDS_IN = re.compile(r"\b(recebid[oa]|cr[eé]dito em conta|dep[oó]sito|sal[aá]rio|estorno|reembolso|rendimentos?|resgate)\b", re.I)
WORDS_OUT = re.compile(r"\b(enviad[oa]|pagamento|pagto|pgto|compra|tarifa|saque|d[eé]bito|aplica[cç][aã]o|iof|recarga)\b", re.I)
ACCOUNT = re.compile(r"\b(?:conta(?:\s+corrente|\s+digital|\s+de\s+pagamento)?|c/c)\b\s*(?:n[ºo°.]*)?\s*:?\s*(\d[\d.]{2,}\s?-?\s?[\dxX]?)\b", re.I)
BANKS = {
    "BBC Digital": r"\bbbc\b", "Nubank": r"\bnubank\b|\bnu pagamentos\b", "Santander": r"\bsantander\b",
    "Banco Inter": r"\bbanco inter\b", "Itaú": r"\bita[uú]\b", "Bradesco": r"\bbradesco\b",
    "Banco do Brasil": r"\bbanco do brasil\b", "Caixa": r"\bcaixa econ[oô]mica\b",
}
COLUMNS = {
    "in": r"^(cr[eé]ditos?|entradas?)\b", "out": r"^(d[eé]bitos?|sa[ií]das?)\b",
    "balance": r"^saldos?\b", "value": r"^(valor|valores|quantia)\b",
    "text": r"^(data|descri[cç][aã]o|hist[oó]rico|lan[cç]amentos?|movimenta[cç][aã]o|docto|documento|tipo|detalhes)\b",
}


class ScannedPdfError(InvalidStatementError):
    pass


@dataclass
class Line:
    text: str
    # Posição horizontal de cada caractere de `text`.
    starts: list[float]
    ends: list[float]
    top: float
    height: float
    page: int

    def right_edge(self, end: int) -> float:
        return self.ends[end - 1]


@dataclass
class Amount:
    value: Decimal
    sign: int  # 0 quando o texto não diz
    left: float
    right: float


@dataclass
class Row:
    day: date
    description: str
    value: Decimal
    sign: int
    balance: Decimal | None = None
    details: list[str] = field(default_factory=list)


def read_lines(content: bytes) -> list[Line]:
    lines: list[Line] = []
    try:
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            if len(pdf.pages) > MAX_PAGES:
                raise InvalidStatementError(f"O PDF passa de {MAX_PAGES} páginas. Exporte um período menor.")
            for number, page in enumerate(pdf.pages):
                words = page.extract_words(x_tolerance=1.5, y_tolerance=2, keep_blank_chars=False)
                lines += _group(words, number)
                page.close()
    except InvalidStatementError:
        raise
    except PdfminerException as error:
        if error.args and isinstance(error.args[0], PDFPasswordIncorrect):
            raise InvalidStatementError(
                "O PDF tem senha. Abra o arquivo, use Imprimir e Salvar como PDF, e envie a cópia sem senha."
            )
        raise InvalidStatementError("O PDF está danificado ou não pôde ser aberto.")
    except Exception:
        # Um PDF malformado pode falhar em qualquer ponto da biblioteca.
        raise InvalidStatementError("O PDF está danificado ou não pôde ser aberto.")
    if not lines:
        raise ScannedPdfError("O PDF é uma imagem, sem texto para ler. Baixe o extrato pelo site ou aplicativo do banco.")
    return lines


def _group(words: list[dict], page: int) -> list[Line]:
    """Junta em linhas as palavras que estão na mesma altura."""
    rows: list[list[dict]] = []
    for word in sorted(words, key=lambda w: ((w["top"] + w["bottom"]) / 2, w["x0"])):
        middle = (word["top"] + word["bottom"]) / 2
        if rows and abs(middle - (rows[-1][0]["top"] + rows[-1][0]["bottom"]) / 2) <= 3:
            rows[-1].append(word)
        else:
            rows.append([word])

    lines = []
    for row in rows:
        row.sort(key=lambda w: w["x0"])
        text, starts, ends = "", [], []
        for word in row:
            if text:
                # Dois espaços marcam um vão de coluna.
                gap = "  " if word["x0"] - ends[-1] > 8 else " "
                text += gap
                starts += [ends[-1]] * len(gap)
                ends += [ends[-1]] * len(gap)
            step = (word["x1"] - word["x0"]) / len(word["text"])
            text += word["text"]
            starts += [word["x0"] + step * i for i in range(len(word["text"]))]
            ends += [word["x0"] + step * (i + 1) for i in range(len(word["text"]))]
        first = row[0]
        lines.append(Line(text, starts, ends, first["top"], first["bottom"] - first["top"], page))
    return lines


def _to_date(match: re.Match, end: date) -> date | None:
    """Sem ano no texto, vale o mais recente que não passe do fim do período."""
    try:
        if match["iso"]:
            return date.fromisoformat(match["iso"])
        month = int(match["m"]) if match["m"] else MONTHS.index(match["mon"][:3].lower()) + 1
        year = match["y"] or match["y2"]
        if year:
            return date(int(year) + (2000 if len(year) == 2 else 0), month, int(match["d"]))
        day = date(end.year, month, int(match["d"]))
        return day if day <= end else day.replace(year=end.year - 1)
    except ValueError:
        return None


def _period_end(lines: list[Line], today: date) -> date:
    days = []
    for line in lines:
        for match in DATE.finditer(line.text):
            if match["iso"] or match["y"] or match["y2"]:
                day = _to_date(match, today)
                if day and day <= today:
                    days.append(day)
    return max(days, default=today)


def _amounts(line: Line, start: int) -> tuple[list[Amount], str]:
    """Os valores da linha e o texto que sobra sem eles."""
    found, rest, position = [], "", start
    for match in AMOUNT.finditer(line.text, start):
        marks = "".join(match[g] or "" for g in ("s1", "s2", "s3"))
        sign = -1 if re.search(r"[-−–D]", marks) else 1 if re.search(r"[+C]", marks) else 0
        found.append(Amount(
            Decimal(match["n"].replace(".", "").replace(",", ".")), sign,
            line.starts[match.start()], line.right_edge(match.end()),
        ))
        rest += line.text[position:match.start()] + "  "
        position = match.end()
    rest += line.text[position:]
    return found, " ".join(re.sub(r"R\$", " ", rest).split()).strip(" -–|")


def _header(line: Line) -> dict[str, tuple[float, float]] | None:
    """As colunas de valor, se a linha for o cabeçalho da tabela."""
    if AMOUNT.search(line.text):
        return None
    columns, matched = {}, 0
    for match in re.finditer(r"\S+", line.text):
        for kind, pattern in COLUMNS.items():
            if re.match(pattern, match[0], re.I):
                matched += 1
                if kind != "text":
                    columns.setdefault(kind, (line.starts[match.start()], line.right_edge(match.end())))
    return columns if columns and matched >= 2 else None


def _column(amount: Amount, columns: dict[str, tuple[float, float]]) -> str:
    def distance(edges: tuple[float, float]) -> float:
        left, right = edges
        return min(abs(amount.right - right), abs(amount.left - left),
                   abs((amount.left + amount.right) / 2 - (left + right) / 2))
    return min(columns, key=lambda kind: distance(columns[kind]))


def _signed(amount: Amount) -> Decimal:
    return -amount.value if amount.sign < 0 else amount.value


class _Reader:
    """Percorre as linhas guardando a data, as colunas e a seção em vigor."""

    def __init__(self, end: date):
        self.end = end
        self.rows: list[Row] = []
        self.opening: Decimal | None = None
        self.closing: tuple[date | None, Decimal] | None = None
        self.daily: list[tuple[date, Decimal]] = []
        self.day: date | None = None
        self.columns: dict[str, tuple[float, float]] = {}
        self.section = 0
        self.pending: list[str] = []
        self.last: Line | None = None
        self.text_left: float | None = None

    def read(self, line: Line) -> None:
        header = _header(line)
        if header:
            self.columns, self.pending, self.last = header, [], None
            return

        start, dated = 0, LEADING_DATE.match(line.text)
        if dated:
            day = _to_date(dated, self.end)
            if day:
                start = dated.end()
                if self.day != day:
                    self.section = 0
                self.day = day
                time = TIME.match(line.text[start:])
                start += time.end() if time else 0
                # Data de lançamento e data de efetivação lado a lado.
                second = LEADING_DATE.match(line.text[start:])
                start += second.end() if second and _to_date(second, self.end) else 0
        amounts, text = _amounts(line, start)

        if BALANCE.search(text) and not dated_transaction(text):
            self._balance(text, amounts, bool(dated))
        elif SUMMARY.search(text):
            self.section = 1 if TOTAL_IN.search(text) else -1 if TOTAL_OUT.search(text) else self.section
            self.pending, self.last = [], None
        elif amounts and self.day:
            self._transaction(line, start, text, amounts)
        elif dated and not text:
            self.pending, self.last = [], None
        elif not amounts:
            self._text(line, text, bool(dated))

    def _balance(self, text: str, amounts: list[Amount], dated: bool) -> None:
        self.pending, self.last = [], None
        if not amounts:
            return
        value = _signed(amounts[-1])
        if OPENING.search(text):
            if self.opening is None:
                self.opening = value
        elif re.search(r"bloquead|limite|dispon[ií]vel.*limite|investi", text, re.I):
            return
        else:
            inner = DATE.search(text)
            day = (_to_date(inner, self.end) if inner else None) or (self.day if self.rows or dated else None)
            if re.search(r"\bdia\b", text, re.I) and day:
                self.daily.append((day, value))
            else:
                self.closing = (day, value)

    def _transaction(self, line: Line, start: int, text: str, amounts: list[Amount]) -> None:
        value, balance = amounts[0], None
        sign = 0
        if self.columns:
            kinds = [(_column(a, self.columns), a) for a in amounts]
            # Uma coluna de valor vazia costuma vir como 0,00.
            moved = [(k, a) for k, a in kinds if k != "balance" and a.value]
            balance = next((_signed(a) for k, a in kinds if k == "balance"), None)
            if not moved:
                if balance is not None and not text:
                    self.daily.append((self.day, balance))
                return
            kind, value = moved[0]
            sign = {"in": 1, "out": -1}.get(kind, 0)
        elif len(amounts) > 1:
            value, balance = amounts[-2], _signed(amounts[-1])
        if not value.value:
            return

        if not text and self.pending:
            text = " ".join(self.pending)
        self.rows.append(Row(
            self.day, text or "Lançamento sem descrição", value.value, sign or value.sign or self.section, balance,
        ))
        self.pending, self.last = [], line
        # Onde começa a descrição: o que a continua fica alinhado com ela.
        first = re.search(r"[^\W\d_]", line.text[start:]) if text else None
        self.text_left = line.starts[start + first.start()] if first else None

    def _text(self, line: Line, text: str, dated: bool) -> None:
        """Linha só de texto: continua o lançamento de cima ou abre o de baixo."""
        near = (
            self.last is not None and not dated and self.last.page == line.page
            and line.top - self.last.top <= 2.2 * max(line.height, self.last.height)
            and (self.text_left is None or abs(line.starts[0] - self.text_left) <= 6)
        )
        if near and self.rows and len(self.rows[-1].details) < 3:
            self.rows[-1].details.append(text)
            self.last = line
        else:
            self.pending = ([] if dated else self.pending[-1:]) + [text]
            self.last = None


def dated_transaction(text: str) -> bool:
    """"Pix saldo parado" não existe, mas "Rendimento do saldo" é lançamento."""
    return bool(re.search(r"\brendimento\b", text, re.I))


def _signs_from_balance(rows: list[Row], opening: Decimal | None) -> None:
    """Descobre entrada ou saída pela mudança do saldo de uma linha para outra."""
    def fits(order: list[Row]) -> list[int]:
        signs, previous = [], opening
        for row in order:
            delta = None if previous is None or row.balance is None else row.balance - previous
            signs.append(1 if delta == row.value else -1 if delta == -row.value else 0)
            previous = row.balance
        return signs

    # Há bancos que listam do mais novo para o mais antigo.
    forward, backward = fits(rows), fits(rows[::-1])[::-1]
    for row, sign in zip(rows, max(forward, backward, key=lambda s: sum(map(bool, s)))):
        row.sign = row.sign or sign


def _by_words(description: str) -> int:
    into, out = bool(WORDS_IN.search(description)), bool(WORDS_OUT.search(description))
    return into - out


def parse(content: bytes, name: str, today: date) -> Statement:
    lines = read_lines(content)
    whole = "\n".join(line.text for line in lines)
    if re.search(r"pagamento m[ií]nimo", whole, re.I) and re.search(r"\bfatura\b", whole, re.I):
        raise InvalidStatementError("Parece uma fatura de cartão. Em PDF, o app lê só extratos de conta.")

    reader = _Reader(_period_end(lines, today))
    for line in lines:
        reader.read(line)
    rows = reader.rows
    if not rows:
        raise InvalidStatementError("O app não reconheceu nenhum lançamento neste PDF.")

    _signs_from_balance(rows, reader.opening)
    bank = next((label for label, pattern in BANKS.items() if re.search(pattern, whole, re.I)), "")
    match = ACCOUNT.search(whole)
    number = re.sub(r"\W", "", match[1]) if match else ""
    # Sem banco nem número, o nome do arquivo evita misturar contas diferentes.
    identity = f"{bank}|{number}" if bank or number else name

    entries, unclear, total = [], set(), Decimal(0)
    seen: Counter[str] = Counter()
    for row in rows:
        description = " ".join([row.description, *row.details])[:255]
        sign = row.sign = row.sign or _by_words(description)
        key = f"pdf|{identity}|{row.day}|{sign * row.value or row.value}|{description}"
        seen[key] += 1
        external_id = hashlib.sha256(f"{key}|{seen[key]}".encode()).hexdigest()
        if not sign:
            unclear.add(external_id)
        total += sign * row.value
        entries.append(StatementEntry(
            external_id=external_id, description=description, amount=row.value,
            type=TransactionType.INCOME if sign > 0 else TransactionType.EXPENSE, date=row.day,
        ))

    balance, balance_date, matches = _check(reader, rows, total, bool(unclear))
    return Statement(
        account_id=hashlib.sha256(f"pdf|{identity}".encode()).hexdigest(),
        label=" ".join(filter(None, [bank or ("Conta" if number else name[:60]), number and f"final {number[-4:]}"])),
        is_credit_card=False, entries=entries, balance=balance, balance_date=balance_date,
        unclear=frozenset(unclear), matches_balance=matches,
    )


def _check(
    reader: _Reader, rows: list[Row], total: Decimal, unclear: bool
) -> tuple[Decimal | None, date | None, bool | None]:
    """O saldo final, a data dele e se a soma dos lançamentos chega nele."""
    last_day = max(row.day for row in rows)
    newest_first = rows[0].day > rows[-1].day
    running = [r.balance for r in (rows if newest_first else rows[::-1]) if r.balance is not None and r.day == last_day]
    daily = [value for day, value in reader.daily if day == last_day]

    final = None
    if reader.closing and (reader.closing[0] is None or reader.closing[0] >= last_day):
        final = reader.closing[1]
    elif running:
        final = running[0]
    elif daily:
        final = daily[-1]

    opening = reader.opening
    if opening is None:
        # Sem saldo anterior, o saldo depois do primeiro lançamento o revela.
        ordered = rows[::-1] if newest_first else rows
        if ordered[0].balance is not None and ordered[0].sign:
            opening = ordered[0].balance - ordered[0].sign * ordered[0].value

    matches = None if final is None or opening is None else not unclear and opening + total == final
    if final is None and opening is not None and not unclear:
        final = opening + total
    return final, last_day if final is not None else None, matches


# --- Modelo sem dados pessoais ---

# Palavras de formulário, que ajudam a entender o desenho e não dizem nada
# sobre a pessoa. Todo o resto vira "a", e todo dígito vira 9.
SAFE_WORDS = set(
    "a ao as com da das de do dos e em no na nos para pelo pela por saldo anterior inicial final atual do dia periodo "
    "total entrada entradas saida saidas credito creditos debito debitos valor valores data hora descricao historico "
    "lancamento lancamentos movimentacao movimentacoes extrato conta corrente digital pagamento agencia banco bbc "
    "documento docto tipo detalhes pix ted doc tef boleto recebido recebida enviado enviada transferencia compra "
    "cartao tarifa saque deposito rendimento aplicacao resgate estorno disponivel bloqueado limite pagina "
    "segunda terca quarta quinta sexta feira sabado domingo janeiro fevereiro marco abril maio junho julho agosto "
    "setembro outubro novembro dezembro jan fev mar abr mai jun jul ago set out nov dez r c d".split()
)


def _mask(match: re.Match) -> str:
    word = match[0]
    plain = unicodedata.normalize("NFKD", word).encode("ascii", "ignore").decode().lower()
    return word if plain in SAFE_WORDS else re.sub(r"[^\W\d_]", lambda c: "A" if c[0].isupper() else "a", word)


def anonymous_layout(content: bytes) -> str:
    """O desenho do PDF, com a posição de cada trecho e sem nenhum dado."""
    lines = read_lines(content)
    if len(lines) > 90:
        lines = lines[:70] + lines[-20:]
    result = []
    for line in lines:
        parts = []
        for match in re.finditer(r"\S+(?: \S+)*", line.text):
            hidden = re.sub(r"[^\W_]+", _mask, re.sub(r"\d", "9", match[0]))
            parts.append(f"[{line.starts[match.start()]:.0f}] {hidden}")
        result.append(f"p{line.page + 1} y{line.top:.0f} " + " ".join(parts))
    return "\n".join(result)
