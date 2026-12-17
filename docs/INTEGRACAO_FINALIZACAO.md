# Integração da finalização do SIAAG

## Branch de trabalho
`finalizacao-relatorios-usuarios-auditoria`

Esta branch reúne os ajustes dos relatórios, administração de usuários e auditoria. Ela permanece separada da `main` para revisão e integração controlada no repositório principal do SIAAG.

## O que foi alterado

- Usuários: cadastro, edição, alteração de senha, ativação/bloqueio e gestão de permissões.
- Auditoria: eventos de cadastro/edição/bloqueio de usuários, concessão/revogação de permissões, autenticação e operações patrimoniais.
- Relatórios: o relatório de animais mostra a última pesagem registrada; o relatório veterinário reúne atendimentos e ocorrências.
- Catálogo de permissões: script idempotente para inserir/atualizar os códigos definidos pela aplicação.
- Testes: cenários de rotas de usuários e relatórios, além de workflow de CI.

## Preparação do banco

Com o PostgreSQL e o schema já aplicados, execute:

```bash
python scripts/seed_permissions.py
```

O script sincroniza a tabela `permissoes` com os códigos definidos em `app/permissions.py`. Ele não cria o schema nem substitui migrações.

## Validação local

```bash
pip install -r requirements.txt
pip install pytest
python -m compileall -q app scripts
python -m pytest -q tests/test_reports.py tests/test_user_routes.py
```

Os testes precisam ser executados em ambiente com as dependências instaladas. A validação de integração com PostgreSQL e a publicação na Vercel ainda precisam ser confirmadas no ambiente do projeto.

## Trazer a branch para outro clone

No clone do repositório de destino, adicione este repositório como remoto e busque a branch:

```bash
git remote add siaag-finalizacao https://github.com/fabio2289/SIAAG-CAP.git
git fetch siaag-finalizacao finalizacao-relatorios-usuarios-auditoria
git switch -c integracao-finalizacao-siaag
git merge --no-ff siaag-finalizacao/finalizacao-relatorios-usuarios-auditoria
```

Revise conflitos e execute os testes antes de integrar à branch principal do repositório de destino.
