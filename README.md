SIAAG — Sistema Integrado de Administração Agropecuária
Sistema web desenvolvido para apoiar a administração da Fazenda Escola do Instituto Federal do Piauí (IFPI) — Campus Paulistana, reunindo informações e rotinas do setor agropecuário em um único ambiente.
Projeto acadêmico desenvolvido no contexto da disciplina de Programação Avançada para Web.

Objetivo
Centralizar registros e consultas relacionados à Fazenda Escola, melhorar a organização das informações e oferecer acesso conforme as permissões de cada usuário.
Funcionalidades e módulos
- Autenticação: acesso por usuário e senha.
- Dashboard: painel inicial com informações e atalhos.
- Usuários e permissões: administração de contas e controle de acesso.
- Animais: cadastro, consulta e acompanhamento dos registros.
- Estoque: produtos, lotes e movimentações.
- Atividades: registro e consulta de atividades agropecuárias.
- Veterinária: atendimentos, histórico e ocorrências dos animais.
- Aulas práticas: registros relacionados às atividades de ensino.
- Patrimônio: cadastro e acompanhamento de bens e manutenção.
- Pesquisa: registros de atividades de pesquisa.
- Relatórios e auditoria: consultas e rastreabilidade de operações.
A disponibilidade de cada ação depende das permissões atribuídas ao usuário.
Tecnologias
- Backend: Python e Flask.
- Frontend: HTML, CSS e JavaScript.
- Banco de dados utilizado pelo código atual: PostgreSQL, acessado por psycopg.
- Configuração: variáveis de ambiente com python-dotenv.
- Hospedagem: Vercel, com ponto de entrada em api/index.py.
Estrutura do projeto
SIAAG/
├── api/
│   └── index.py
├── app/
│   ├── auth/
│   ├── dashboard/
│   ├── users/
│   ├── animals/
│   ├── inventory/
│   ├── activities/
│   ├── veterinary/
│   ├── classes/
│   ├── assets/
│   ├── research/
│   ├── reports/
│   ├── repositories/
│   ├── static/
│   └── templates/
├── database/
│   ├── schema.sql
│   └── migrations/
├── docs/
├── scripts/
├── tests/
├── config.py
├── requirements.txt
├── run.py
└── api/index.py
Executar localmente
Pré-requisitos
- Python 3.11 ou superior.
- PostgreSQL disponível.
- Git.
1. Clonar o repositório
git clone https://github.com/Savio-Markes/SIAAG.git
cd SIAAG
2. Criar e ativar o ambiente virtual
Windows (PowerShell):
python -m venv .venv
.venv\Scripts\Activate.ps1
Linux/macOS:
python3 -m venv .venv
source .venv/bin/activate
3. Instalar as dependências
python -m pip install --upgrade pip
pip install -r requirements.txt
4. Configurar as variáveis de ambiente
Crie um arquivo .env na raiz do projeto:
SECRET_KEY=gere-uma-chave-secreta-forte
DATABASE_URL=postgresql://USUARIO:SENHA@HOST:5432/NOME_DO_BANCO
SESSION_COOKIE_SECURE=false
Substitua os valores pelos dados do seu PostgreSQL. Não compartilhe nem envie o arquivo .env ao GitHub. Em produção, utilize uma chave secreta própria e configure SESSION_COOKIE_SECURE=true quando a aplicação estiver servida por HTTPS.
5. Preparar o banco de dados
O código atual da aplicação utiliza PostgreSQL e espera a URL de conexão na variável DATABASE_URL.

Atenção: o arquivo database/schema.sql presente no repositório contém comandos e tipos da sintaxe MySQL. Ele não deve ser executado diretamente em PostgreSQL sem adaptação. A estrutura utilizada no ambiente precisa ser conferida e compatibilizada antes da inicialização. Este README não afirma que exista uma migração PostgreSQL validada para substituir esse processo.

Após preparar as tabelas e os dados básicos necessários, sincronize o catálogo de permissões, se aplicável:
python scripts/seed_permissions.py
6. Iniciar a aplicação
python run.py
O Flask inicia em modo de desenvolvimento. Acesse o endereço local indicado no terminal, normalmente http://127.0.0.1:5000.
Testes
Instale o pytest:
pip install pytest
Execute a suíte:
python -m pytest -q
Os testes dependem das configurações e dos serviços necessários ao ambiente. Resultados locais não substituem a validação da aplicação publicada e da conexão com o banco de produção.
Publicação na Vercel
O repositório possui o ponto de entrada api/index.py, que cria a aplicação Flask por meio de create_app().
1. Importe o repositório Savio-Markes/SIAAG na Vercel.
2. Configure as variáveis de ambiente necessárias, principalmente SECRET_KEY e DATABASE_URL.
3. Garanta que a instância PostgreSQL esteja acessível pela aplicação publicada.
4. Faça o deploy da branch configurada como produção.
5. Após o deploy, teste autenticação, dashboard, permissões e os módulos essenciais.
Não coloque credenciais, senhas ou dados reais de usuários no repositório.
Segurança e boas práticas
- O acesso às funcionalidades é controlado por autenticação e permissões.
- A chave secreta e a URL do banco devem ser mantidas em variáveis de ambiente.
- Não versionar arquivos .env, credenciais, bancos de produção ou backups com dados pessoais.
- Testar alterações antes de integrá-las à branch principal.
- Mudanças em tabelas, campos e permissões devem ser documentadas e coordenadas entre os integrantes.
Equipe
Projeto desenvolvido por estudantes do IFPI — Campus Paulistana. Consulte o histórico de commits do repositório para acompanhar as contribuições individuais.
Situação do projeto
O SIAAG está em desenvolvimento e evolução. A cobertura dos módulos, os fluxos disponíveis e as regras operacionais devem ser validados no ambiente publicado e com os responsáveis pelo setor antes de serem considerados definitivos.
SIAAG — Sistema Integrado de Administração Agropecuária
IFPI — Campus Paulistana
