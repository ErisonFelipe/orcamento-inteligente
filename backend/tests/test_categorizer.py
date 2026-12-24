from app.services import categorizer as module
from app.services.categorizer import TransactionCategorizer


def test_so_sugere_quando_conhece_alguma_palavra(db, add, monkeypatch, tmp_path):
    # Evita sobrescrever o modelo real, treinado com os dados do usuário.
    monkeypatch.setattr(module, "MODEL_PATH", str(tmp_path / "modelo.joblib"))
    add("Uber centro", "20.00", "expense", "2026-10-01", "Transporte")
    add("Mercado bairro", "90.00", "expense", "2026-10-02", "Mercado")

    categorizer = TransactionCategorizer()
    assert categorizer.train(db)
    assert categorizer.predict("Uber aeroporto") is not None
    assert categorizer.predict("Imobiliária Silva") is None
