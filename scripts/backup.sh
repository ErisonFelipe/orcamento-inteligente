#!/bin/sh
# Faz uma cópia do banco por dia. Roda no serviço "backup" do docker-compose.
umask 077
DIR="${BACKUP_DIR:-/backups}"
# Ao ligar o computador, o banco pode demorar a aceitar conexões. Esperar um dia
# para tentar de novo deixaria sem cópia quem desliga o computador toda noite.
RETRY_SECONDS="${BACKUP_RETRY_SECONDS:-60}"

while true; do
  file="$DIR/orcamento-$(date +%Y-%m-%d_%H%M).dump"
  # Grava com outro nome e só renomeia no fim, para nunca haver cópia pela metade.
  if pg_dump --format=custom --no-owner --file="$file.parcial" && mv "$file.parcial" "$file"; then
    echo "Cópia criada: $file"
    # Só apaga as antigas depois de uma cópia nova dar certo.
    find "$DIR" -name 'orcamento-*.dump' -mtime +14 -delete
    status=0
    wait_seconds=86400
  else
    rm -f "$file.parcial"
    echo "ERRO: a cópia do banco falhou. Nova tentativa em $RETRY_SECONDS segundos." >&2
    status=1
    wait_seconds="$RETRY_SECONDS"
  fi
  [ "$1" = "--uma-vez" ] && exit "$status"
  sleep "$wait_seconds"
done
