from app.db.ownership import set_current_user
from app.models import Category, User
from app.services.categorizer import category_predictor


def test_so_sugere_quando_conhece_alguma_palavra(db, add):
    add("Uber centro", "20.00", "expense", "2026-10-01", "Transporte")
    assert category_predictor(db)("Uber aeroporto") is None  # uma categoria só não ensina nada
    add("Mercado bairro", "90.00", "expense", "2026-10-02", "Mercado")

    predict = category_predictor(db)
    transport = db.query(Category).filter_by(name="Transporte").one().id
    assert predict("Uber aeroporto") == transport
    assert predict("Imobiliária Silva") is None


def test_nao_aprende_com_outra_conta(db, add):
    add("Uber centro", "20.00", "expense", "2026-10-01", "Transporte")
    add("Mercado bairro", "90.00", "expense", "2026-10-02", "Mercado")
    other = User(name="Bia", email="bia@exemplo.com")
    db.add(other)
    db.commit()
    set_current_user(db, other.id)
    assert category_predictor(db)("Uber aeroporto") is None
