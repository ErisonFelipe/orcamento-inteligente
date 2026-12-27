"""
Serviço de Inteligência Artificial para categorização automática de transações.

Usa TF-IDF (para transformar texto em vetores numéricos) e LinearSVC (para
classificação). Cada conta tem o seu modelo, treinado só com o histórico dela.
"""

from collections.abc import Callable

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Transaction

# Por conta: a situação do histórico no treino e o modelo (None se há poucos dados).
_models: dict[int, tuple[tuple, Pipeline | None]] = {}


def _train(db: Session) -> Pipeline | None:
    rows = db.execute(
        select(Transaction.description, Transaction.category_id).where(Transaction.category_id.isnot(None))
    ).all()
    # Precisa de pelo menos 2 categorias diferentes para aprender.
    if len({row.category_id for row in rows}) < 2:
        return None
    model = Pipeline([
        ("tfidf", TfidfVectorizer(lowercase=True, ngram_range=(1, 2))),
        ("clf", LinearSVC(random_state=42)),
    ])
    try:
        return model.fit([row.description for row in rows], [row.category_id for row in rows])
    except ValueError:  # nenhuma descrição tem palavras que sirvam
        return None


def category_predictor(db: Session) -> Callable[[str], int | None]:
    """
    Devolve a função que sugere a categoria de uma descrição, ou None quando não
    há como saber. Treina de novo se o histórico da conta mudou.
    """
    user_id = db.info["user_id"]
    state = tuple(db.execute(
        select(func.count(), func.max(Transaction.updated_at), func.sum(Transaction.category_id))
        .select_from(Transaction).where(Transaction.category_id.isnot(None))
    ).one())
    if user_id not in _models or _models[user_id][0] != state:
        _models[user_id] = (state, _train(db))
    model = _models[user_id][1]

    def predict(text: str) -> int | None:
        # Sem nenhuma palavra conhecida, o modelo devolveria sempre a mesma
        # categoria, que é um chute. Melhor não sugerir nada.
        if model is None or model.named_steps["tfidf"].transform([text]).nnz == 0:
            return None
        return int(model.predict([text])[0])

    return predict
