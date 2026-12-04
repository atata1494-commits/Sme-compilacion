"""Pruebas de la migración SQLite v6 para conocimientos del asistente."""
from pathlib import Path
import sqlite3
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "docs" / "SQLITE_SCHEMA.sql"
MIGRATION = ROOT / "docs" / "SQLITE_MIGRATION_V6_CONOCIMIENTOS.sql"


class SQLiteMigrationV6KnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.executescript(SCHEMA.read_text(encoding="utf-8"))

    def tearDown(self):
        self.connection.close()

    def test_v6_creates_reviewable_versioned_knowledge_records(self):
        self.connection.executescript(MIGRATION.read_text(encoding="utf-8"))
        columns = {row[1] for row in self.connection.execute(
            "PRAGMA table_info(sme_conocimientos)"
        )}
        self.assertTrue({
            "id", "titulo", "categoria", "estado", "version", "fuente",
            "creado_por_usuario_id", "aprobado_por_usuario_id",
            "aprobado_at_utc", "version_anterior_id", "created_at_utc",
            "payload_json", "revision"
        }.issubset(columns))
        self.assertEqual(self.connection.execute("PRAGMA user_version").fetchone()[0], 6)
        metadata = dict(self.connection.execute("SELECT key, value FROM app_metadata"))
        self.assertEqual(metadata["schema_version"], "6")

    def test_new_knowledge_defaults_to_pending_and_keeps_review_provenance(self):
        self.connection.executescript(MIGRATION.read_text(encoding="utf-8"))
        self.connection.execute(
            "INSERT INTO sme_conocimientos "
            "(id, titulo, creado_por_usuario_id, created_at_utc, payload_json) "
            "VALUES (?, ?, ?, ?, ?)",
            ("knowledge-1", "Procedimiento de prueba", "admin-1",
             "2026-12-04T12:00:00Z", '{"id":"knowledge-1","contenido":"Dato de prueba"}'),
        )
        row = self.connection.execute(
            "SELECT estado, version, aprobado_por_usuario_id, aprobado_at_utc "
            "FROM sme_conocimientos WHERE id='knowledge-1'"
        ).fetchone()
        self.assertEqual(row, ("pendiente_revision", 1, None, None))

    def test_v6_is_idempotent_and_preserves_existing_knowledge(self):
        self.connection.executescript(MIGRATION.read_text(encoding="utf-8"))
        self.connection.execute(
            "INSERT INTO sme_conocimientos "
            "(id, titulo, estado, version, creado_por_usuario_id, created_at_utc, payload_json) "
            "VALUES ('knowledge-2', 'Regla revisada', 'aprobado', 2, 'admin-1', "
            "'2026-12-04T12:00:00Z', '{\"id\":\"knowledge-2\"}')"
        )
        self.connection.executescript(MIGRATION.read_text(encoding="utf-8"))
        row = self.connection.execute(
            "SELECT titulo, estado, version FROM sme_conocimientos WHERE id='knowledge-2'"
        ).fetchone()
        self.assertEqual(row, ("Regla revisada", "aprobado", 2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
