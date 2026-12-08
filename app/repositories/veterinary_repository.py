from app.extensions import get_db


class VeterinaryRepositoryError(Exception):
    pass


def listar_animais():
    with get_db().cursor() as cursor:
        cursor.execute("SELECT id,identificacao,nome,especie,raca FROM animais WHERE ativo=1 ORDER BY identificacao")
        return cursor.fetchall()


def listar_responsaveis():
    with get_db().cursor() as cursor:
        cursor.execute("SELECT id,nome FROM usuarios WHERE ativo=1 ORDER BY nome")
        return cursor.fetchall()


def animal_ativo(animal_id):
    with get_db().cursor() as cursor:
        cursor.execute("SELECT 1 FROM animais WHERE id=%s AND ativo=1", (animal_id,))
        return cursor.fetchone() is not None


def usuario_ativo(user_id):
    with get_db().cursor() as cursor:
        cursor.execute("SELECT 1 FROM usuarios WHERE id=%s AND ativo=1", (user_id,))
        return cursor.fetchone() is not None


def buscar_animal(animal_id):
    with get_db().cursor() as cursor:
        cursor.execute("SELECT id,identificacao,nome,especie,raca FROM animais WHERE id=%s", (animal_id,))
        return cursor.fetchone()


def listar_atendimentos(filtros):
    condicoes, params = ["1=1"], []
    if filtros.get("animal"):
        condicoes.append("(an.identificacao LIKE %s OR an.nome LIKE %s)")
        params.extend([f"%{filtros['animal']}%", f"%{filtros['animal']}%"])
    if filtros.get("data"):
        condicoes.append("DATE(v.data_hora)=%s")
        params.append(filtros["data"])
    sql = f"""SELECT v.*,an.identificacao,an.nome AS nome_animal,u.nome AS responsavel_nome
        FROM atendimentos_veterinarios v JOIN animais an ON an.id=v.animal_id
        LEFT JOIN usuarios u ON u.id=v.responsavel_id WHERE {' AND '.join(condicoes)}
        ORDER BY v.data_hora DESC,v.id DESC"""
    with get_db().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def obter_indicadores():
    with get_db().cursor() as cursor:
        cursor.execute("""SELECT COUNT(*) total_atendimentos,
            SUM(data_retorno IS NOT NULL AND data_retorno>=CURDATE()) retornos_previstos,
            COUNT(DISTINCT animal_id) animais_atendidos FROM atendimentos_veterinarios""")
        return cursor.fetchone()


def buscar_atendimento(atendimento_id):
    with get_db().cursor() as cursor:
        cursor.execute("SELECT * FROM atendimentos_veterinarios WHERE id=%s", (atendimento_id,))
        return cursor.fetchone()


def _audit(cursor, user_id, action, entity, record_id, details):
    cursor.execute("""INSERT INTO logs_auditoria
        (usuario_id,data_hora,modulo,acao,entidade,registro_id,resultado,detalhes_resumidos)
        VALUES (%s,NOW(),'veterinaria',%s,%s,%s,'sucesso',%s)""",
        (user_id, action, entity, record_id, details))


def _save(table, fields, data, user_id, record_id=None):
    allowed = {
        "atendimentos_veterinarios": ("animal_id", "data_hora", "responsavel_id", "motivo", "avaliacao", "procedimento", "tratamento_informado", "recomendacao", "data_retorno", "observacoes"),
        "ocorrencias_animais": ("animal_id", "data_hora", "tipo", "descricao", "responsavel_id", "proximo_acompanhamento", "situacao", "observacoes"),
    }
    if table not in allowed:
        raise VeterinaryRepositoryError("Tipo de registro veterinário inválido.")
    columns = allowed[table]
    connection = get_db()
    try:
        with connection.cursor() as cursor:
            if record_id:
                cursor.execute(f"SELECT id FROM {table} WHERE id=%s FOR UPDATE", (record_id,))
                if not cursor.fetchone():
                    raise VeterinaryRepositoryError("Registro veterinário não encontrado.")
                assignments = ",".join(f"{key}=%s" for key in columns)
                if table == "atendimentos_veterinarios":
                    assignments += ",atualizado_em=NOW()"
                cursor.execute(f"UPDATE {table} SET {assignments} WHERE id=%s", [data.get(key) for key in columns] + [record_id])
                action = "editar_atendimento" if table == "atendimentos_veterinarios" else "editar_ocorrencia"
                saved_id = record_id
            else:
                extra = ",criado_em" + (",atualizado_em" if table == "atendimentos_veterinarios" else "")
                values = ",".join(["%s"] * len(columns)) + ",NOW()" + (",NOW()" if table == "atendimentos_veterinarios" else "")
                cursor.execute(f"INSERT INTO {table} ({','.join(columns)}{extra}) VALUES ({values})", [data.get(key) for key in columns])
                saved_id = cursor.lastrowid
                action = "cadastrar_atendimento" if table == "atendimentos_veterinarios" else "cadastrar_ocorrencia"
            _audit(cursor, user_id, action, table, saved_id, f"Registro {saved_id} salvo para animal #{data['animal_id']}.")
        connection.commit()
        return saved_id
    except Exception as error:
        connection.rollback()
        if isinstance(error, VeterinaryRepositoryError):
            raise
        raise VeterinaryRepositoryError("Não foi possível salvar o registro veterinário.") from error


def criar_atendimento(data, user_id):
    return _save("atendimentos_veterinarios", None, data, user_id)


def editar_atendimento(record_id, data, user_id):
    return _save("atendimentos_veterinarios", None, data, user_id, record_id)


def _delete(table, record_id, user_id, action):
    connection = get_db()
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"SELECT id,animal_id FROM {table} WHERE id=%s FOR UPDATE", (record_id,))
            row = cursor.fetchone()
            if not row:
                raise VeterinaryRepositoryError("Registro veterinário não encontrado.")
            cursor.execute(f"DELETE FROM {table} WHERE id=%s", (record_id,))
            _audit(cursor, user_id, action, table, record_id, f"Registro #{record_id} excluído; animal #{row['animal_id']}.")
        connection.commit()
        return True
    except Exception as error:
        connection.rollback()
        if isinstance(error, VeterinaryRepositoryError):
            raise
        raise VeterinaryRepositoryError("Não foi possível excluir o registro veterinário.") from error


def excluir_atendimento(record_id, user_id):
    return _delete("atendimentos_veterinarios", record_id, user_id, "excluir_atendimento")


def historico_atendimentos(animal_id):
    with get_db().cursor() as cursor:
        cursor.execute("SELECT * FROM atendimentos_veterinarios WHERE animal_id=%s ORDER BY data_hora DESC,id DESC", (animal_id,))
        return cursor.fetchall()


def historico_ocorrencias(animal_id):
    with get_db().cursor() as cursor:
        cursor.execute("SELECT * FROM ocorrencias_animais WHERE animal_id=%s ORDER BY data_hora DESC,id DESC", (animal_id,))
        return cursor.fetchall()


def pesagens_animal(animal_id):
    with get_db().cursor() as cursor:
        cursor.execute("SELECT data_pesagem,peso_kg,observacao FROM pesagens_animal WHERE animal_id=%s ORDER BY data_pesagem DESC,id DESC", (animal_id,))
        return cursor.fetchall()


def listar_ocorrencias(animal_id=None):
    sql = "SELECT o.*,a.identificacao,a.nome AS nome_animal,u.nome AS responsavel_nome FROM ocorrencias_animais o JOIN animais a ON a.id=o.animal_id LEFT JOIN usuarios u ON u.id=o.responsavel_id"
    params = ()
    if animal_id:
        sql += " WHERE o.animal_id=%s"
        params = (animal_id,)
    sql += " ORDER BY o.data_hora DESC,o.id DESC"
    with get_db().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def criar_ocorrencia(data, user_id):
    return _save("ocorrencias_animais", None, data, user_id)


def editar_ocorrencia(record_id, data, user_id):
    return _save("ocorrencias_animais", None, data, user_id, record_id)


def excluir_ocorrencia(record_id, user_id):
    return _delete("ocorrencias_animais", record_id, user_id, "excluir_ocorrencia")
