from datetime import date
from decimal import Decimal

from app.models.transaction import TransactionType
from app.services.projection import Entry, project

TODAY = date(2026, 12, 10)


def entry(description, amount, type_, year, month, day):
    return Entry(description, Decimal(amount), TransactionType(type_), date(year, month, day))


def monthly(description, amount, type_, months, day=5, year=2026):
    return [entry(description, amount, type_, year, m, day) for m in months]


def series(description, amount, type_, start_year, start_month, count, day=5):
    result = []
    for i in range(count):
        index = start_year * 12 + start_month - 1 + i
        result.append(entry(
            f"{description} ({i + 1}/{count})", amount, type_, index // 12, index % 12 + 1, day
        ))
    return result


def test_sem_lancamentos_tudo_zero():
    result = project([], TODAY)
    assert len(result.months) == 12
    assert result.current_balance == 0
    assert all(m.income == m.expense == m.balance == 0 for m in result.months)


def test_salario_recorrente_nao_entra_em_dobro():
    result = project(series("Salário", "5000", "income", 2026, 9, 12), TODAY)
    assert [m.income for m in result.months] == [Decimal(5000)] * 12
    assert result.months[-1].balance == 4 * 5000 + 12 * 5000


def test_parcelas_param_quando_acabam():
    # 6 parcelas a partir de outubro: a última cai em março.
    result = project(series("Notebook", "300", "expense", 2026, 10, 6), TODAY, months=5)
    assert [m.expense for m in result.months] == [300, 300, 300, 0, 0]


def test_conta_mensal_ja_lancada_no_futuro_nao_dobra():
    entries = monthly("Aluguel", "1500", "expense", [9, 10, 11, 12])
    entries.append(entry("aluguel ", "1600", "expense", 2027, 1, 5))
    result = project(entries, TODAY, months=2)
    # Janeiro usa o valor lançado; fevereiro, o hábito.
    assert [m.expense for m in result.months] == [1600, 1500]


def test_lancamento_avulso_soma_ao_habito():
    entries = monthly("Aluguel", "1500", "expense", [9, 10, 11, 12])
    entries.append(entry("IPVA", "900", "expense", 2027, 1, 20))
    result = project(entries, TODAY, months=2)
    assert [m.expense for m in result.months] == [2400, 1500]


def test_gasto_frequente_agendado_consome_a_media():
    entries = [
        entry("Mercado", "200", "expense", 2026, m, d) for m in (9, 10, 11) for d in (1, 8, 15, 22)
    ]
    entries.append(entry("Mercado", "200", "expense", 2027, 1, 3))
    result = project(entries, TODAY, months=1)
    assert result.months[0].expense == 800


def test_conta_que_comecou_ha_dois_meses_vale_o_valor_cheio():
    entries = monthly("Padaria", "30", "expense", [9, 10, 11])
    entries += monthly("Academia", "120", "expense", [10, 11])
    assert project(entries, TODAY, months=1).months[0].expense == 150


def test_historico_curto_nao_divide_por_tres():
    entries = [entry("Mercado", "200", "expense", 2026, 11, d) for d in (2, 9, 16)]
    result = project(entries, TODAY, months=1)
    assert result.months[0].expense == 600
    assert result.average_expense == 600


def test_primeiro_mes_de_uso():
    entries = [
        entry("Salário", "5000", "income", 2026, 12, 5),
        entry("Mercado", "100", "expense", 2026, 12, 3),
        entry("Mercado", "210", "expense", 2026, 12, 9),
    ]
    result = project(entries, TODAY, months=1)
    # 310 em 10 dias dão 961 em 31 dias; o salário não vira salário por dia.
    assert result.current_month.income == 5000
    assert result.current_month.expense == 961
    assert (result.months[0].income, result.months[0].expense) == (5000, 961)


def test_mes_atual_inclui_o_que_ainda_vai_cair():
    entries = monthly("Salário", "5000", "income", [9, 10, 11], day=25)
    entries += monthly("Aluguel", "1500", "expense", [9, 10, 11, 12])
    entries.append(entry("Dentista", "400", "expense", 2026, 12, 20))
    result = project(entries, TODAY, months=1)
    # Aluguel pago não se repete, dentista agendado e salário do dia 25 entram.
    assert result.current_month.income == 5000
    assert result.current_month.expense == 1900
    assert result.current_month.balance == result.current_balance + 5000 - 400


def test_ultimo_dia_do_mes_nao_espera_mais_nada():
    entries = monthly("Aluguel", "1500", "expense", [9, 10, 11])
    result = project(entries, date(2026, 12, 31), months=0)
    assert result.current_month.expense == 0


def test_simulacao_substitui_a_renda_recorrente():
    entries = series("Salário", "5000", "income", 2026, 9, 12)
    entries.append(entry("Restituição IR", "800", "income", 2027, 1, 20))
    result = project(entries, TODAY, months=2, simulated_income=Decimal(3000))
    assert [m.income for m in result.months] == [3800, 3000]
    assert result.current_month.income == 5000


def test_saldo_de_cada_mes_fecha_com_o_anterior():
    entries = series("Salário", "5000", "income", 2026, 9, 12)
    entries += monthly("Aluguel", "1500", "expense", [9, 10, 11, 12])
    result = project(entries, TODAY)
    previous = result.current_month.balance
    for month in result.months:
        assert month.balance == previous + month.income - month.expense
        previous = month.balance
