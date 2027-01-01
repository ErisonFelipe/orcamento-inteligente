# 💰 Orçamento Inteligente

Aplicação web completa para controle financeiro pessoal, gestão de patrimônio e insights com Inteligência Artificial.

> **Status do projeto:** ✅ Etapas 1 a 8 concluídas. Pronta para Deploy.
> **Última atualização:** 2026-11-16

---

## 📋 Índice
1. [Visão geral](#-visão-geral)
2. [Stack tecnológica](#-stack-tecnológica)
3. [Funcionalidades](#-funcionalidades)
4. [Estrutura de pastas](#-estrutura-de-pastas)
5. [Modelo de dados atual](#-modelo-de-dados-atual)
6. [API — Referência de endpoints](#-api--referência-de-endpoints)
7. [Histórico de Etapas](#-histórico-de-etapas)

---

## 🎯 Visão geral

O **Orçamento Inteligente** vai além de um simples caderno de gastos. Ele foi desenhado para ser um **Gestor de Patrimônio**, permitindo ao usuário:
- Controlar o fluxo de caixa mensal e anual.
- Registrar receitas recorrentes (ex: salário) e despesas parceladas (ex: empréstimos).
- Acompanhar a evolução do patrimônio líquido (Caixa + Investimentos).
- Distribuir aportes de investimentos e gerenciar o "caixa da corretora" (dinheiro não alocado).
- Receber categorização automática de gastos via Machine Learning.

---

## 🧱 Stack tecnológica

| Camada | Tecnologia |
| :--- | :--- |
| **Backend** | Python 3.10+, FastAPI, SQLAlchemy 2.0, Alembic |
| **Banco de Dados** | PostgreSQL |
| **Frontend** | React 18, Vite, TypeScript, Tailwind CSS v4, shadcn/ui |
| **Estado & Dados** | TanStack Query, Axios, React Hook Form, Zod |
| **Gráficos** | Recharts |
| **Inteligência Artificial** | Scikit-learn (TF-IDF + LinearSVC) |

---

## 🚀 Funcionalidades Principais

- **Contas:**
  - Cada pessoa entra com e-mail e senha e só vê os próprios dados.
  - Para criar uma conta é preciso o código definido em `APP_PASSWORD`.
- **Transações Avançadas:**
  - CRUD completo de receitas e despesas.
  - Cálculo matemático direto no campo de valor (ex: `1600 * 2`).
  - **Recorrência:** Criar o salário do ano inteiro em um clique.
  - **Parcelamento:** Dividir despesas mensalmente de forma automática e precisa.
  - Ao excluir uma parcela ou repetição, dá para excluir a série inteira de uma vez.
  - **Filtros:** busca na descrição, várias categorias (ou todas menos algumas), conta, forma de pagamento, situação e faixa de valor. Ficam na URL.
  - **Ações em massa:** categoria, conta, pagar hoje, repetir nos próximos meses, exportar (CSV ou OFX) e excluir.
  - **Desfazer:** exclusões e ações em massa podem ser desfeitas pelo aviso que aparece na hora.
- **Importação de extrato (OFX e PDF):**
  - Lê vários extratos de conta e de cartão de uma vez, com revisão antes de gravar.
  - Aceita OFX e, para contas, também PDF. No PDF, confere se a soma dos lançamentos chega ao saldo do banco.
  - Se um PDF não for lido, gera um modelo do desenho dele, sem os dados, para ajustar a leitura.
  - Calcula o saldo inicial de cada conta pelo saldo que o banco informa. Ele entra no saldo, mas não conta como receita.
  - Desmarca transferências entre contas próprias, aplicações e resgates.
  - Não repete o que já foi importado e avisa sobre o que parece já ter sido digitado.
- **Orçamento por categoria:**
  - Limite mensal por categoria, com alerta antes de estourar (pela previsão do mês).
  - Sugestão de limite a partir da média de gastos, com corte só na parte variável.
- **Simulador:**
  - Compara a previsão atual com cenários de corte de gastos, compra ou financiamento (Tabela Price) e mudança de renda.
  - Sugere as categorias em que cortar rende mais. Nada é gravado nas transações.
- **Investimentos & Patrimônio:**
  - Gestão de ativos (Ações, Renda Fixa, etc.).
  - **Aporte é transferência:** sai do saldo em conta, entra no investimento e não conta como despesa. O que ainda não foi debitado fica como "Aguardando débito na conta" até a baixa; o que já existia antes do app não mexe no saldo.
  - O total separa o que está aplicado do que está parado em caixa.
  - Patrimônio atual, total aportado e rentabilidade aparecem separados: aporte novo não conta como rendimento.
  - Cada classe mostra o que importa nela: taxa, liquidez e vencimento na renda fixa; quantidade, preço médio e preço atual em ações e cotas.
  - Aportar mais, resgatar ou vender e registrar proventos, dizendo se o dinheiro passou pela conta, pelo caixa da corretora ou se o saldo já inclui. Tudo fica no histórico e pode ser desfeito.
  - Lista agrupada por classe ou ordenada por valor, rentabilidade e data.
  - **Rateio de Aportes:** Distribuição do valor transferido entre ativos e cálculo automático do "Caixa da Corretora" (sobra).
  - Painel Anual de Patrimônio Líquido.
- **Balanço patrimonial ("estou rico?"):**
  - Ativo menos passivo. Saldo, investimentos e parcelas a vencer entram sozinhos; bens e outras dívidas são cadastrados.
  - Todas as linhas têm editar e excluir. As que o app calcula levam para as transações ou os investimentos que as formam.
  - Cada bem ou dívida informa quanto põe ou tira do bolso por mês.
  - As parcelas de cada dívida entram sozinhas nas transações, na data de vencimento. Quando a data chega, a parcela conta como paga e a dívida diminui.
  - Ao importar um extrato, a parcela que já está lançada vem desmarcada, para não contar duas vezes.
  - Veredito: rico é quem tem patrimônio líquido de 25 anos das despesas médias atuais.
- **Revisar lançamentos:**
  - Categoriza de uma vez todas as transações com a mesma pessoa ou loja. Os próximos extratos aprendem a escolha.
  - Transações que citam o nome do dono das contas viram transferência: mexem no saldo, mas não são receita nem despesa.
  - Mostra só o nome de quem recebeu ou pagou. A descrição completa do banco continua gravada.
- **Início e IA:**
  - Quanto há nas contas hoje (com correção do saldo), patrimônio (com a conta que leva a ele) e veredito.
  - Com mais dívidas do que bens, estima em quantos meses o patrimônio chega a zero no ritmo atual.
  - O que já entrou e saiu no mês, o que ainda deve acontecer e a sobra prevista, com comparação com o mês anterior.
  - Gastos por categoria, com a cor e o ícone de cada uma, e mês a mês. Clicar em uma categoria abre as transações dela.
  - Previsão de 12 meses, só com pelo menos 2 meses completos de histórico. Até lá, mostra o que falta importar, as contas dos próximos 7 dias, os limites do mês e as últimas transações.
  - Sugestão automática de categoria (IA) ao digitar a descrição.

---

## 🗂 Estrutura de pastas

```
orcamento-inteligente/
│
├── backend/
│   ├── alembic/              # Migrações (Alembic)
│   ├── app/
│   │   ├── main.py           # App FastAPI + Startup da IA
│   │   ├── core/config.py    # Settings via .env
│   │   ├── db/               # Conexão SQLAlchemy
│   │   ├── models/           # Transaction, Category, Investment
│   │   ├── schemas/          # Pydantic (Create, Read, Update, Bulk)
│   │   ├── crud/             # Lógica de banco de dados
│   │   ├── api/v1/           # Endpoints REST
│   │   └── services/         # categorizer.py (IA)
│   └── requirements.txt
│
├── frontend/
│   └── src/
│       ├── components/       # Layout, UI (shadcn) e Módulos (transactions, categories)
│       ├── contexts/         # Dialog Context
│       ├── hooks/            # React Query (use-transactions, use-investments, etc)
│       ├── lib/              # Utils, Formatadores, Validadores (Zod)
│       ├── pages/            # Telas (Dashboard, Investimentos, Patrimônio)
│       └── services/         # Cliente Axios
│
└── README.md
```

---

## 🗃 Modelo de dados atual

Todas as tabelas de dados têm `user_id` (FK para `users`, ON DELETE CASCADE). O filtro por conta é automático: veja `backend/app/db/ownership.py`. Modelos novos devem herdar de `Owned`.

### Tabela `users`
- `id` (PK), `name`, `email` (Unique), `password_hash`, `created_at`

### Tabela `categories`
- `id` (PK), `name` (não se repete na mesma conta), `color`, `created_at`, `updated_at`

### Tabela `transactions`
- `id` (PK), `description`, `amount` (Numeric 12,2), `type` (Enum: income/expense)
- `category_id` (FK, ON DELETE SET NULL), `date`, `created_at`, `updated_at`

### Tabela `imported_transactions`
- `user_id` + `external_id` (PK, identifica o lançamento no extrato), `transaction_id` (FK, ON DELETE CASCADE), `created_at`

### Tabela `account_openings`
- `user_id` + `account_id` (PK, identifica a conta no extrato), `label`, `amount` (Numeric 12,2), `date`

### Tabela `balance_items`
- `id` (PK), `kind` (asset/liability), `name`, `value` e `monthly_flow` (Numeric 12,2), `created_at`, `updated_at`

### Tabela `investment_transfers`
- `investment_id` (PK e FK, ON DELETE CASCADE), `amount` (Numeric 12,2). Só existe quando o valor que saiu da conta foi informado; sem registro, vale o aporte inteiro
- `pending` (Numeric 12,2): quanto ainda vai sair da conta, sem efeito no saldo

### Tabela `budgets`
- `category_id` (PK e FK, ON DELETE CASCADE), `monthly_limit` (Numeric 12,2), `created_at`, `updated_at`

### Tabela `investments`
- `id` (PK), `name`, `type` (String: Ações, Renda Fixa, Caixa), `amount` (Numeric 12,2)
- `rate`, `liquidity` (daily/maturity), `maturity` e `quantity` (Numeric 18,8), todos opcionais
- `date`, `created_at`, `updated_at`

### Tabela `investment_events`
- `id` (PK), `investment_id` (FK, ON DELETE CASCADE), `batch` (liga os dois lados de uma troca com o caixa)
- `kind` (contribution/withdrawal/income/valuation), `route` (account/pending/cash/position/none; só `account` mexe no saldo), `date`, `amount`
- `cost_change`, `value_change`, `quantity_change`, `pending_change`: o que mudou no investimento, para poder desfazer

---

## 🌐 API — Referência de endpoints

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/api/v1/transactions` | Lista com filtros e paginação |
| `POST` | `/api/v1/transactions` | Cria transação única |
| `POST` | `/api/v1/transactions/bulk` | **Cria múltiplas transações (parcelas/recorrência)** |
| `GET` | `/api/v1/transactions/{id}/series` | Parcelas ou repetições criadas junto com a transação |
| `DELETE` | `/api/v1/transactions/{id}` | Exclui a transação; com `?series=true`, a série inteira |
| `POST` | `/api/v1/transactions/actions/{delete,update,pay,repeat}` | Ações em massa; devolvem `undo_id` |
| `POST` | `/api/v1/transactions/undo/{undo_id}` | Desfaz uma ação em massa |
| `POST` | `/api/v1/transactions/export` | Baixa transações em CSV ou OFX |
| `POST` | `/api/v1/transactions/predict-category` | **Sugere categoria via IA** |
| `GET` | `/api/v1/categories` | Lista categorias |
| `POST` | `/api/v1/imports/preview` | **Lê extratos em OFX ou PDF sem gravar** |
| `POST` | `/api/v1/imports/pdf-layout` | Mostra o desenho de um PDF, sem os dados |
| `GET` `DELETE` | `/api/v1/imports/openings` | Lista e exclui saldos iniciais |
| `POST` | `/api/v1/imports` | Grava os lançamentos escolhidos |
| `GET` | `/api/v1/balance` | **Balanço patrimonial e veredito** |
| `POST` `PUT` `DELETE` | `/api/v1/balance/items` | Cadastra, altera e exclui bens e dívidas |
| `GET` | `/api/v1/organize` | **Transações sem categoria, em grupos, e nomes do dono** |
| `POST` | `/api/v1/organize/categories` | Categoriza várias transações |
| `POST` `DELETE` | `/api/v1/organize/own-names` | Cadastra e exclui nomes do dono das contas |
| `PUT` | `/api/v1/organize/cash` | Corrige o saldo em conta de hoje |
| `GET` | `/api/v1/budgets` | **Situação do orçamento no mês** |
| `PUT` | `/api/v1/budgets/{category_id}` | Define o limite mensal de uma categoria |
| `DELETE` | `/api/v1/budgets/{category_id}` | Remove o limite |
| `POST` | `/api/v1/simulations` | **Simula um cenário de até 60 meses** |
| `GET` | `/api/v1/simulations/suggestions` | Sugere onde cortar gastos |
| `GET` | `/api/v1/investments` | Lista ativos |
| `POST` | `/api/v1/investments/aportes` | Compra ativos com dinheiro novo e com o caixa |
| `GET` `POST` | `/api/v1/investments/{id}/events` | Histórico; aportar mais, resgatar ou registrar provento |
| `DELETE` | `/api/v1/investments/{id}/events/{event_id}` | Desfaz uma movimentação |
| `POST` | `/api/v1/investments/bulk` | **Cria múltiplos ativos (rateio de aporte)** |
| `GET` | `/api/v1/dashboard/summary` | Resumo mensal, gráficos e previsão |
| `GET` | `/api/v1/dashboard/wealth` | **Patrimônio Líquido Anual e Projeções** |

---

## 📝 Histórico de Etapas

| Etapa | Descrição | Status |
| :--- | :--- | :---: |
| 1 a 3 | Setup, Backend CRUD e Frontend Base (UI/UX) | ✅ |
| 4 | Categorias Relacionais, Alembic e Modais | ✅ |
| 5 | Dashboard e Gráficos com Recharts | ✅ |
| 6 | IA de Categorização Automática (Scikit-learn) | ✅ |
| 7 | Previsão de Saldo e Alertas | ✅ |
| 8 | Módulo de Investimentos, Patrimônio e Lote (Bulk) | ✅ |
| **9** | **Deploy em produção** | ⏳ |

---

## 🔮 Como a previsão é calculada

Todas as telas usam o mesmo motor (`backend/app/services/projection.py`). Cada mês futuro soma:

1. o que já está lançado para aquele mês;
2. a média por descrição dos últimos 3 meses completos, sem repetir uma conta que já esteja lançada. Se o histórico começa depois do dia 7, o primeiro mês fica fora da média.

Despesas parceladas param na última parcela. Receitas recorrentes continuam depois da última repetição.

## 🌐 Usar em qualquer lugar

O passo a passo para publicar com senha, HTTPS e cópia diária do banco está em [docs/publicar.md](docs/publicar.md).

## 🧪 Testes

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest
```

Os testes usam um banco temporário em memória e nunca acessam o banco configurado no `.env`.
