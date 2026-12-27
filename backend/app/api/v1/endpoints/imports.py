"""
Endpoints REST da importação de extratos.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.v1.endpoints.dashboard import Today
from app.db.ownership import UnknownCategoryError
from app.db.session import get_db
from app.models import AccountOpening
from app.schemas.statement import (
    ImportRequest, ImportResult, Opening, PdfLayout, PreviewRequest, StatementFile, StatementPreview,
)
from app.services import ofx, pdf_statement, statement_import

router = APIRouter(prefix="/imports", tags=["imports"])

MAX_FILE_SIZE = 5 * 1024 * 1024
PDF_SIGNATURE = b"%PDF-"


@router.post("/preview", response_model=StatementPreview, summary="Ler extratos em OFX ou PDF sem gravar")
def preview_statements(payload: PreviewRequest, db: Annotated[Session, Depends(get_db)], today: Today):
    statements = []
    for file in payload.files:
        if len(file.content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail=f"{file.name}: passa de 5 MB. Exporte um período menor.")
        try:
            if PDF_SIGNATURE in file.content[:1024]:
                statements.append(pdf_statement.parse(file.content, file.name, today))
            else:
                statements += ofx.parse(file.content)
        except ofx.InvalidStatementError as error:
            raise HTTPException(status_code=400, detail=f"{file.name}: {error}")
    return statement_import.preview(db, statements)


@router.post("/pdf-layout", response_model=PdfLayout, summary="Desenho de um PDF, sem os dados")
def get_pdf_layout(payload: StatementFile):
    """Serve para ajustar a leitura de um banco sem que ninguém veja o extrato."""
    if len(payload.content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="O arquivo passa de 5 MB.")
    try:
        return PdfLayout(layout=pdf_statement.anonymous_layout(payload.content))
    except ofx.InvalidStatementError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post(
    "", response_model=ImportResult, status_code=status.HTTP_201_CREATED,
    summary="Gravar os lançamentos escolhidos",
)
def confirm_import(payload: ImportRequest, db: Annotated[Session, Depends(get_db)]):
    try:
        return statement_import.confirm(db, payload)
    except (IntegrityError, UnknownCategoryError):
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Nada foi importado: os dados mudaram durante a revisão. Envie o arquivo de novo.",
        )


@router.get("/openings", response_model=list[Opening], summary="Saldos iniciais das contas")
def list_openings(db: Annotated[Session, Depends(get_db)]):
    return db.scalars(select(AccountOpening).order_by(AccountOpening.label))


@router.delete(
    "/openings/{account_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Excluir um saldo inicial"
)
def delete_opening(account_id: str, db: Annotated[Session, Depends(get_db)]) -> None:
    opening = db.scalar(select(AccountOpening).where(AccountOpening.account_id == account_id))
    if opening is None:
        raise HTTPException(status_code=404, detail="Saldo inicial não encontrado.")
    db.delete(opening)
    db.commit()
