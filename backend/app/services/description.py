"""
Descrição de extrato em linguagem de gente.

"Transferência enviada pelo Pix - LOJA X LTDA - 00.000.000/0001-00 - BANCO Y
(0000) Agência: 1 Conta: 2" vira título "LOJA X LTDA" e detalhe "Pix enviado".
O texto original continua gravado.
"""

import re

KINDS = [
    (r"transfer[eê]ncia enviada pelo pix|pix enviado|pix env\b", "Pix enviado"),
    (r"transfer[eê]ncia recebida pelo pix|pix recebido|pix rec\b", "Pix recebido"),
    (r"reembolso recebido pelo pix", "Reembolso por Pix"),
    (r"transfer[eê]ncia enviada|(?:ted|doc) enviad[ao]", "Transferência enviada"),
    (r"transfer[eê]ncia recebida|(?:ted|doc) recebid[ao]", "Transferência recebida"),
    (r"compra no d[eé]bito(?: via nupay)?|compra (?:com )?cart[aã]o (?:de )?(?:deb|d[eé]bito)(?: mc| visa)?", "Compra no débito"),
    (r"compra no cr[eé]dito", "Compra no crédito"),
    (r"pagamento de boleto(?: efetuado)?", "Boleto pago"),
]
KIND = re.compile("^(?:" + "|".join(f"(?P<k{i}>{pattern})" for i, (pattern, _) in enumerate(KINDS)) + r")\b[\s\-–:]*", re.I)
# CPF, CNPJ (também mascarados) e dados bancários, que vêm depois do nome.
EXTRA = re.compile(
    r"\s*(?:[-–]\s*)?(?:[•*x]{3}\.|\d{3}\.\d{3}\.\d{3}-|\d{2}\.\d{3}\.\d{3}/|\bag[eê]ncia:|\(\d{4}\)).*$", re.I | re.S
)


# Forma de pagamento de cada tipo, na ordem de KINDS.
METHODS = ("pix", "pix", "pix", "transfer", "transfer", "debit", "credit", "boleto")


def payment_method(description: str) -> str | None:
    match = KIND.match(description)
    if not match:
        return None
    return next(method for i, method in enumerate(METHODS) if match[f"k{i}"])


def split(description: str) -> tuple[str, str | None]:
    """Título (quem ou o quê) e detalhe (como o dinheiro se moveu)."""
    match = KIND.match(description)
    if not match:
        return description, None
    rest = EXTRA.sub("", description[match.end():]).strip(" -–")
    if not rest:
        return description, None
    label = next(label for i, (_, label) in enumerate(KINDS) if match[f"k{i}"])
    return rest, label
