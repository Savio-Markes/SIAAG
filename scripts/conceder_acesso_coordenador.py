"""Bootstrap administrativo manual do SIAAG.

Execute somente após aplicar database/migrations/003_catalogo_permissoes_usuarios.sql.
Não concede privilégios automaticamente durante a inicialização da aplicação.
"""
from app import create_app
from app.extensions import get_db


app = create_app()

with app.app_context():
    login = input("Login da conta coordenadora já cadastrada: ").strip().lower()
    if not login:
        raise SystemExit("Login obrigatório.")

    confirmacao = input(
        f"Confirma conceder todas as permissões existentes a '{login}'? Digite SIM: "
    ).strip()

    if confirmacao != "SIM":
        raise SystemExit("Operação cancelada.")

    conexao = get_db()
    try:
        with conexao.cursor() as cursor:
            cursor.execute(
                "SELECT id, ativo FROM usuarios WHERE login = %s LIMIT 1",
                (login,)
            )
            usuario = cursor.fetchone()
            if not usuario:
                raise SystemExit("Conta não encontrada. Cadastre-a primeiro.")
            if not usuario["ativo"]:
                raise SystemExit("A conta está inativa. Ative-a antes do bootstrap.")

            cursor.execute("""
                INSERT INTO usuario_permissoes
                    (usuario_id, permissao_id, concedido_por)
                SELECT %s, p.id, %s
                FROM permissoes p
                WHERE NOT EXISTS (
                    SELECT 1 FROM usuario_permissoes up
                    WHERE up.usuario_id = %s AND up.permissao_id = p.id
                )
                RETURNING permissao_id
            """, (usuario["id"], usuario["id"], usuario["id"]))
            concedidas = len(cursor.fetchall())

            cursor.execute("""
                INSERT INTO logs_auditoria
                    (usuario_id, data_hora, modulo, acao, entidade,
                     registro_id, resultado, detalhes_resumidos)
                VALUES (%s, NOW(), 'usuarios', 'bootstrap_permissoes',
                        'usuarios', %s, 'sucesso', %s)
            """, (
                usuario["id"], usuario["id"],
                f"Bootstrap administrativo manual: {concedidas} permissões atribuídas a {login}."
            ))

        conexao.commit()
        print(f"Concluído: {concedidas} permissões novas atribuídas a {login}.")
    except Exception:
        conexao.rollback()
        raise
