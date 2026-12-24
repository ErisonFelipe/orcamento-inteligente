#!/bin/sh
# Faz uma cópia do banco por dia. Roda no serviço "backup" do docker-compose.
umask 077
DIR="${BACKUP_DIR:-/backups}"

while true; do
  file="$DIR/orcamento-$(date +%Y-%m-%d_%H%M).dump"
  # Grava com outro nome e só renomeia no fim, para nunca haver cópia pela metade.
  if pg_dump --format=custom --no-owner --file="$file.parcial" && mv "$file.parcial" "$file"; then
    echo "Cópia criada: $file"
    # Só apaga as antigas depois de uma cópia nova dar certo.
    find "$DIR" -name 'orcamento-*.dump' -mtime +14 -delete
  else
    rm -f "$file.parcial"
    echo "ERRO: a cópia do banco falhou." >&2
  fi
  [ "$1" = "--uma-vez" ] && exit
  sleep 86400
done
