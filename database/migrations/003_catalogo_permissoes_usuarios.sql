-- SIAAG | Cadastro idempotente do catálogo de permissões
-- Executar no PostgreSQL do ambiente após confirmar o schema da tabela permissoes.
INSERT INTO permissoes (codigo, modulo, acao, descricao) VALUES
('dashboard.visualizar','dashboard','visualizar','Visualizar o painel principal'),
('usuarios.visualizar','usuarios','visualizar','Consultar usuários'),
('usuarios.administrar','usuarios','administrar','Cadastrar, editar, bloquear contas e administrar permissões'),
('animais.visualizar','animais','visualizar','Consultar animais'),
('animais.criar','animais','criar','Cadastrar animais'),
('animais.editar','animais','editar','Editar animais'),
('veterinaria.registrar','veterinaria','registrar','Registrar atendimento veterinário'),
('veterinaria.consultar_historico','veterinaria','consultar_historico','Consultar histórico veterinário'),
('estoque.visualizar','estoque','visualizar','Consultar estoque'),
('estoque.criar_produto','estoque','criar_produto','Cadastrar produtos'),
('estoque.movimentar','estoque','movimentar','Registrar movimentações de estoque'),
('atividades.visualizar','atividades','visualizar','Consultar atividades'),
('atividades.registrar','atividades','registrar','Registrar atividades'),
('aulas.visualizar','aulas','visualizar','Consultar aulas práticas'),
('aulas.registrar','aulas','registrar','Registrar aulas práticas'),
('pesquisa.visualizar','pesquisa','visualizar','Consultar pesquisas'),
('pesquisa.registrar','pesquisa','registrar','Registrar pesquisas'),
('patrimonio.visualizar','patrimonio','visualizar','Consultar patrimônio'),
('patrimonio.registrar_manutencao','patrimonio','registrar_manutencao','Registrar manutenção patrimonial'),
('patrimonio.excluir','patrimonio','excluir','Dar baixa ou excluir patrimônio conforme regra'),
('relatorios.visualizar','relatorios','visualizar','Consultar relatórios'),
('auditoria.visualizar','auditoria','visualizar','Consultar auditoria')
ON CONFLICT (codigo) DO UPDATE
SET modulo = EXCLUDED.modulo,
    acao = EXCLUDED.acao,
    descricao = EXCLUDED.descricao;
