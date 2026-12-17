"""Popula/atualiza o catálogo de permissões no PostgreSQL.

Execute após aplicar o schema: python scripts/seed_permissions.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app
from app.extensions import get_db
from app.permissions import PERMISSOES


def seed_permissions():
    app = create_app()
    with app.app_context():
        db = get_db()
        try:
            with db.cursor() as cursor:
                for codigo in sorted(PERMISSOES):
                    modulo, acao = codigo.split(".", 1)
                    cursor.execute("""
                        INSERT INTO permissoes (codigo, modulo, acao, descricao)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (codigo) DO UPDATE
                        SET modulo = EXCLUDED.modulo,
                            acao = EXCLUDED.acao
                    """, (codigo, modulo, acao,
                          f"Permissão para {acao.replace('_', ' ')} no módulo {modulo}."))
            db.commit()
            print(f"Catálogo sincronizado: {len(PERMISSOES)} permissões.")
        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    seed_permissions()
