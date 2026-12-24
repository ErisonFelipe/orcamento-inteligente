"""
Endpoints REST da importação de extratos.
"""

from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.statement import ImportRequest, ImportResult, StatementPreview
from app.services import ofx, statement_import

router = APIRouter(prefix="/imports", tags=["imports"])

# Igual ao limite padrão do nginx, que fica na frente da API.
MAX_FILE_SIZE = 1024 * 1024


@router.post("/ofx/preview", response_model=StatementPreview, summary="Ler um extrato OFX sem gravar")
def preview_ofx(
    content: Annotated[bytes, Body(media_type="application/octet-stream")],
    db: Annotated[Session, Depends(get_db)],
):
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="O arquivo passa de 1 MB. Exporte um período menor.")
    try:
        statement = ofx.parse(content)
    except ofx.InvalidOfxError as error:
        raise HTTPException(status_code=400, detail=str(error))
    return statement_import.preview(db, statement)


@router.post(
    "", response_model=ImportResult, status_code=status.HTTP_201_CREATED,
    summary="Gravar os lançamentos escolhidos",
)
def confirm_import(payload: ImportRequest, db: Annotated[Session, Depends(get_db)]):
    try:
        return statement_import.confirm(db, payload)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Nada foi importado: os dados mudaram durante a revisão. Envie o arquivo de novo.",
        )
