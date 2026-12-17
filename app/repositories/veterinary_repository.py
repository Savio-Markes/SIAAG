
from app.extensions import get_db


class VeterinaryRepositoryError(Exception):
    """Erro de acesso ou persistência do módulo veterinário."""


TABELAS_REGISTROS = {
    "atendimentos_veterinarios": {
        "campos": (
            "animal_id",
            "data_hora",
            "responsavel_id",
            "motivo",
            "avaliacao",
            "procedimento",
            "tratamento_informado",
            "recomendacao",
            "data_retorno",
            "observacoes",
        ),
        "atualiza_em": True,
        "acao_criar": "cadastrar_atendimento",
        "acao_editar": "editar_atendimento",
    },
    "ocorrencias_animais": {
        "campos": (
            "animal_id",
            "data_hora",
            "tipo",
            "descricao",
            "responsavel_id",
            "proximo_acompanhamento",
            "situacao",
            "observacoes",
        ),
        "atualiza_em": False,
        "acao_criar": "cadastrar_ocorrencia",
        "acao_editar": "editar_ocorrencia",
    },
}


def _consultar(sql, parametros=()):
    try:
        with get_db().cursor() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchall()
    except Exception as error:
        raise VeterinaryRepositoryError(
            "Não foi possível consultar os dados veterinários."
        ) from error


def _consultar_um(sql, parametros=()):
    try:
        with get_db().cursor() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchone()
    except Exception as error:
        raise VeterinaryRepositoryError(
            "Não foi possível consultar o registro veterinário."
        ) from error


def listar_animais():
    return _consultar(
        """
        SELECT id, identificacao, nome, especie, raca
        FROM animais
        WHERE ativo IS TRUE
        ORDER BY identificacao
        """
    )


def listar_responsaveis():
    return _consultar(
        """
        SELECT id, nome
        FROM usuarios
        WHERE ativo IS TRUE
        ORDER BY nome
        """
    )


def animal_ativo(animal_id):
    return _consultar_um(
        """
        SELECT 1
        FROM animais
        WHERE id = %s AND ativo IS TRUE
        LIMIT 1
        """,
        (animal_id,),
    ) is not None


def usuario_ativo(user_id):
    return _consultar_um(
        """
        SELECT 1
        FROM usuarios
        WHERE id = %s AND ativo IS TRUE
        LIMIT 1
        """,
        (user_id,),
    ) is not None


def buscar_animal(animal_id):
    return _consultar_um(
        """
        SELECT id, identificacao, nome, especie, raca
        FROM animais
        WHERE id = %s
        LIMIT 1
        """,
        (animal_id,),
    )


def listar_atendimentos(filtros=None):
    filtros = filtros or {}
    condicoes = ["1 = 1"]
    parametros = []

    if filtros.get("animal"):
        condicoes.append(
            "(an.identificacao LIKE %s OR an.nome LIKE %s)"
        )
        termo = f"%{filtros['animal']}%"
        parametros.extend((termo, termo))

    if filtros.get("data"):
        condicoes.append("DATE(v.data_hora) = %s")
        parametros.append(filtros["data"])

    sql = f"""
        SELECT
            v.*,
            an.identificacao,
            an.nome AS nome_animal,
            u.nome AS responsavel_nome
        FROM atendimentos_veterinarios v
        INNER JOIN animais an ON an.id = v.animal_id
        LEFT JOIN usuarios u ON u.id = v.responsavel_id
        WHERE {" AND ".join(condicoes)}
        ORDER BY v.data_hora DESC, v.id DESC
    """

    return _consultar(sql, parametros)


def obter_indicadores():
    return _consultar_um(
        """
        SELECT
            COUNT(*) AS total_atendimentos,
            COALESCE(
                SUM(
                    data_retorno IS NOT NULL
                    AND data_retorno >= CURDATE()
                ),
                0
            ) AS retornos_previstos,
            COUNT(DISTINCT animal_id) AS animais_atendidos
        FROM atendimentos_veterinarios
        """
    )


def buscar_atendimento(atendimento_id):
    return _consultar_um(
        """
        SELECT *
        FROM atendimentos_veterinarios
        WHERE id = %s
        LIMIT 1
        """,
        (atendimento_id,),
    )


def _audit(cursor, user_id, action, entity, record_id, details):
    cursor.execute(
        """
        INSERT INTO logs_auditoria (
            usuario_id,
            data_hora,
            modulo,
            acao,
            entidade,
            registro_id,
            resultado,
            detalhes_resumidos
        )
        VALUES (%s, NOW(), 'veterinaria', %s, %s, %s, 'sucesso', %s)
        """,
        (user_id, action, entity, record_id, details),
    )


def _save(table, data, user_id, record_id=None):
    configuracao = TABELAS_REGISTROS.get(table)

    if not configuracao:
        raise VeterinaryRepositoryError(
            "Tipo de registro veterinário inválido."
        )

    if not isinstance(data, dict):
        raise VeterinaryRepositoryError(
            "Os dados enviados para gravação são inválidos."
        )

    campos = configuracao["campos"]
    connection = get_db()

    try:
        with connection.cursor() as cursor:
            if record_id is not None:
                cursor.execute(
                    f"SELECT id FROM {table} WHERE id = %s FOR UPDATE",
                    (record_id,),
                )

                if not cursor.fetchone():
                    raise VeterinaryRepositoryError(
                        "Registro veterinário não encontrado."
                    )

                assignments = [f"{campo} = %s" for campo in campos]

                if configuracao["atualiza_em"]:
                    assignments.append("atualizado_em = NOW()")

                valores = [data.get(campo) for campo in campos]
                valores.append(record_id)

                cursor.execute(
                    f"""
                    UPDATE {table}
                    SET {", ".join(assignments)}
                    WHERE id = %s
                    """,
                    valores,
                )

                action = configuracao["acao_editar"]
                saved_id = record_id

            else:
                colunas = list(campos) + ["criado_em"]
                valores_sql = ["%s"] * len(campos) + ["NOW()"]

                if configuracao["atualiza_em"]:
                    colunas.append("atualizado_em")
                    valores_sql.append("NOW()")

                valores = [data.get(campo) for campo in campos]

                cursor.execute(
                    f"""
                    INSERT INTO {table} ({", ".join(colunas)})
                    VALUES ({", ".join(valores_sql)})
                    RETURNING id
                    """,
                    valores,
                )

                registro_criado = cursor.fetchone()
                if not registro_criado:
                    raise VeterinaryRepositoryError(
                        "Não foi possível recuperar o ID do registro criado."
                    )

                saved_id = registro_criado["id"]
                action = configuracao["acao_criar"]

            _audit(
                cursor,
                user_id,
                action,
                table,
                saved_id,
                f"Registro #{saved_id} salvo para o animal #{data['animal_id']}.",
            )

        connection.commit()
        return saved_id

    except VeterinaryRepositoryError:
        connection.rollback()
        raise
    except Exception as error:
        connection.rollback()
        raise VeterinaryRepositoryError(
            "Não foi possível salvar o registro veterinário."
        ) from error


def criar_atendimento(data, user_id):
    return _save(
        "atendimentos_veterinarios",
        data,
        user_id,
    )


def editar_atendimento(record_id, data, user_id):
    return _save(
        "atendimentos_veterinarios",
        data,
        user_id,
        record_id,
    )


def _delete(table, record_id, user_id, action):
    if table not in TABELAS_REGISTROS:
        raise VeterinaryRepositoryError(
            "Tipo de registro veterinário inválido."
        )

    connection = get_db()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT id, animal_id
                FROM {table}
                WHERE id = %s
                FOR UPDATE
                """,
                (record_id,),
            )

            registro = cursor.fetchone()

            if not registro:
                raise VeterinaryRepositoryError(
                    "Registro veterinário não encontrado."
                )

            cursor.execute(
                f"DELETE FROM {table} WHERE id = %s",
                (record_id,),
            )

            _audit(
                cursor,
                user_id,
                action,
                table,
                record_id,
                (
                    f"Registro #{record_id} excluído; "
                    f"animal #{registro['animal_id']}."
                ),
            )

        connection.commit()
        return True

    except VeterinaryRepositoryError:
        connection.rollback()
        raise
    except Exception as error:
        connection.rollback()
        raise VeterinaryRepositoryError(
            "Não foi possível excluir o registro veterinário."
        ) from error


def excluir_atendimento(record_id, user_id):
    return _delete(
        "atendimentos_veterinarios",
        record_id,
        user_id,
        "excluir_atendimento",
    )


def historico_atendimentos(animal_id):
    return _consultar(
        """
        SELECT *
        FROM atendimentos_veterinarios
        WHERE animal_id = %s
        ORDER BY data_hora DESC, id DESC
        """,
        (animal_id,),
    )


def historico_ocorrencias(animal_id):
    return _consultar(
        """
        SELECT *
        FROM ocorrencias_animais
        WHERE animal_id = %s
        ORDER BY data_hora DESC, id DESC
        """,
        (animal_id,),
    )


def pesagens_animal(animal_id):
    return _consultar(
        """
        SELECT data_pesagem, peso_kg, observacao
        FROM pesagens_animal
        WHERE animal_id = %s
        ORDER BY data_pesagem DESC, id DESC
        """,
        (animal_id,),
    )


def listar_ocorrencias(animal_id=None):
    sql = """
        SELECT
            o.*,
            a.identificacao,
            a.nome AS nome_animal,
            u.nome AS responsavel_nome
        FROM ocorrencias_animais o
        INNER JOIN animais a ON a.id = o.animal_id
        LEFT JOIN usuarios u ON u.id = o.responsavel_id
    """

    parametros = ()

    if animal_id is not None:
        sql += " WHERE o.animal_id = %s"
        parametros = (animal_id,)

    sql += " ORDER BY o.data_hora DESC, o.id DESC"

    return _consultar(sql, parametros)


def criar_ocorrencia(data, user_id):
    return _save(
        "ocorrencias_animais",
        data,
        user_id,
    )


def editar_ocorrencia(record_id, data, user_id):
    return _save(
        "ocorrencias_animais",
        data,
        user_id,
        record_id,
    )


def excluir_ocorrencia(record_id, user_id):
    return _delete(
        "ocorrencias_animais",
        record_id,
        user_id,
        "excluir_ocorrencia",
    )
def buscar_ocorrencia(ocorrencia_id):
    return _consultar_um(
        """
        SELECT *
        FROM ocorrencias_animais
        WHERE id = %s
        LIMIT 1
        """,
        (ocorrencia_id,),
    )