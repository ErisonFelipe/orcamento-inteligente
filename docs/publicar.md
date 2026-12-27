# Usar o app em qualquer lugar

O `docker-compose.yml` sobe o banco, a API, o site e a cópia diária do banco. Escolha onde ele vai rodar:

| | Servidor alugado (VPS) | Seu computador + Tailscale |
| :--- | :--- | :--- |
| **Funciona com seu computador desligado** | Sim | Não |
| **Acesso** | Qualquer navegador, com e-mail e senha | Só aparelhos com o Tailscale instalado e a sua conta |
| **Precisa de domínio** | Sim | Não |

## 1. Configurar

Com o [Docker](https://docs.docker.com/get-docker/) instalado, na pasta do projeto:

```bash
cp .env.example .env
```

Preencha o `.env`:

- `APP_PASSWORD`: o código pedido para criar uma conta, com 12 caracteres ou mais.
- `DB_PASSWORD`: a senha do banco. Gere uma com `openssl rand -hex 24`.

**Se você já usava este `docker-compose.yml`**, o banco guarda a senha antiga. Coloque em `DB_PASSWORD` a senha que estava no arquivo antes desta versão.

## 2. Levar seus dados atuais

Pule esta parte se for começar do zero ou se já usava o `docker-compose.yml` nesta máquina.

No computador em que o app roda hoje, crie uma cópia do banco:

```bash
pg_dump --format=custom --no-owner -h localhost -U orcamento_user -f orcamento.dump orcamento_db
```

Leve o arquivo para a pasta do projeto na máquina nova e restaure **antes de subir o resto**:

```bash
docker compose up -d --wait db
docker compose exec -T db pg_restore -U orcamento_user -d orcamento_db --no-owner --exit-on-error < orcamento.dump
```

No PowerShell, que não aceita `<`, use:

```powershell
docker compose cp orcamento.dump db:/tmp/orcamento.dump
docker compose exec db pg_restore -U orcamento_user -d orcamento_db --no-owner --exit-on-error /tmp/orcamento.dump
```

Só desligue o app antigo depois de conferir os números no novo.

## 3a. Servidor alugado

1. Crie um servidor Linux, de preferência com 2 GB de memória.
2. No seu domínio, crie um registro DNS do tipo A apontando para o IP do servidor.
3. No firewall do servidor, libere só as portas 22, 80 e 443.
4. No `.env`, defina o domínio e o acesso externo:

   ```
   SITE_ADDRESS=orcamento.seudominio.com
   BIND_ADDRESS=0.0.0.0
   ```

5. Suba tudo com `docker compose up -d --build`. O certificado HTTPS é criado sozinho.

Nunca use `BIND_ADDRESS=0.0.0.0` com `SITE_ADDRESS=:80`: a senha viajaria sem criptografia.

## 3b. Seu computador com Tailscale

1. Mantenha no `.env` os valores padrão de `SITE_ADDRESS` e `BIND_ADDRESS`.
2. Suba tudo com `docker compose up -d --build`.
3. Instale o [Tailscale](https://tailscale.com/download) no computador e no celular, com a mesma conta.
4. No computador, rode `tailscale serve --bg 80`. O comando mostra o endereço HTTPS para abrir no celular.

## No celular

Abra o endereço no navegador e escolha "Adicionar à tela inicial". O app fica com ícone próprio.

## Cópias do banco

O serviço `backup` cria uma cópia por dia na pasta `backups/` e guarda as dos últimos 14 dias. Elas ficam na mesma máquina que o banco, então **copie uma para outro lugar de vez em quando**.

Para restaurar uma cópia por cima dos dados atuais:

```bash
docker compose stop backend
docker compose exec -T db pg_restore -U orcamento_user -d orcamento_db --clean --if-exists --no-owner --exit-on-error --single-transaction < backups/ARQUIVO.dump
docker compose start backend
```

## Contas

Cada pessoa cria a própria conta na tela de entrada, com o código que está em `APP_PASSWORD`. Uma conta não vê os dados da outra.

**Se você já usava o app antes de existirem contas**, os seus dados vão para a primeira conta criada. Crie a sua antes de passar o código a alguém.

Quem esquecer a senha precisa de uma nova, criada na máquina do app:

```bash
docker compose exec backend python -m app.reset_password maria@exemplo.com
```

Para trocar o código, mude `APP_PASSWORD` no `.env` e rode `docker compose up -d`. As contas continuam valendo, mas todos precisarão entrar de novo.
