"""
Pacote de modelos ORM do projeto.
Importar este pacote registra TODOS os modelos no `Base.metadata`.
"""

from app.models.category import Category
from app.models.transaction import Transaction, TransactionType
from app.models.investment import Investment
from app.models.investment_event import InvestmentEvent
from app.models.investment_transfer import InvestmentTransfer
from app.models.account_opening import AccountOpening
from app.models.balance_item import BalanceItem
from app.models.budget import Budget
from app.models.imported_transaction import ImportedTransaction
from app.models.login_failure import LoginFailure
from app.models.own_name import OwnName
from app.models.undo_batch import UndoBatch
from app.models.user import User

__all__ = ["Category", "Transaction", "TransactionType", "Investment", "Budget", "ImportedTransaction", "LoginFailure", "BalanceItem", "InvestmentTransfer", "InvestmentEvent", "AccountOpening", "OwnName", "UndoBatch", "User"]