"""Vérifier la base avec les mêmes identifiants que FastAPI, sans conserver de test."""
import os
from uuid import uuid4

import psycopg


def check():
    with psycopg.connect(os.environ["SMARTNETWORK_DATABASE_URL"], connect_timeout=5) as conn:
        with conn.transaction(force_rollback=True):
            for table in ("smartnetwork_projects", "smartnetwork_scenarios"):
                token = uuid4().hex
                query = psycopg.sql.SQL(
                    "INSERT INTO {} (id, name, payload) VALUES (%s, %s, %s) RETURNING id"
                ).format(psycopg.sql.Identifier(table))
                if conn.execute(query, (token, "Test SmartNetwork", "{}")).fetchone() != (token,):
                    raise RuntimeError(table)
                print(f"{table} : lecture et ecriture OK")
        print("PostgreSQL : transaction de test annulee.")


if __name__ == "__main__":
    check()
