"""Pruebas de seguridad para la migración SQLite v4 de conocimientos SME."""
from pathlib import Path
import sqlite3
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "docs" / "SQLITE_SCHEMA.sql"
MIGRATION_V3 = ROOT / "docs" / "SQLITE_MIGRATION_V3_TAREAS_AVISOS.sql"
MIGRATION_V4 = ROOT / "docs" / "SQLITE_MIGRATION_V4_CONOCIMIENTOS_SEGURIDAD.sql"
HASH = "a" * 64


class AssistantKnowledgeSecurityTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA.read_text(encoding="utf-8"))
        self.db.executescript(MIGRATION_V3.read_text(encoding="utf-8"))
        self.db.executescript(MIGRATION_V4.read_text(encoding="utf-8"))

    def tearDown(self):
        self.db.close()

    def add_pending(self, knowledge_id="k-1"):
        self.db.execute(
            """INSERT INTO sme_conocimientos
               (id, titulo, categoria, estado, version, fuente,
                creado_por_usuario_id, created_at_utc, payload_json)
               VALUES (?, 'Procedimiento de prueba', 'mecanica',
                       'pendiente_revision', 1, 'manual interno',
                       'user-author', '2026-12-05T12:00:00Z', '{"pasos":["uno"]}')""",
            (knowledge_id,),
        )

    def approve(self, knowledge_id="k-1", actor="owner-1", reason="Verificado"):
        self.db.execute(
            """UPDATE sme_conocimientos
               SET estado='aprobado', revisado_por_usuario_id=?,
                   revisado_at_utc='2026-12-05T13:00:00Z',
                   motivo_decision=?, contenido_sha256=?,
                   aprobado_por_usuario_id=?,
                   aprobado_at_utc='2026-12-05T13:00:00Z',
                   aprobado_contenido_sha256=?
               WHERE id=?""",
            (actor, reason, HASH, actor, HASH, knowledge_id),
        )

    def test_schema_version_and_approved_view_exist(self):
        self.assertEqual(self.db.execute("PRAGMA user_version").fetchone()[0], 4)
        self.assertEqual(
            self.db.execute("SELECT value FROM app_metadata WHERE key='schema_version'").fetchone()[0],
            "4",
        )
        self.assertIsNotNone(self.db.execute(
            "SELECT name FROM sqlite_master WHERE type='view' AND name='vw_sme_conocimientos_aprobados'"
        ).fetchone())

    def test_new_knowledge_must_start_pending(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """INSERT INTO sme_conocimientos
                   (id,titulo,estado,version,creado_por_usuario_id,created_at_utc,payload_json)
                   VALUES ('bad','No aprobado','aprobado',1,'user','now','{}')"""
            )

    def test_pending_never_appears_in_approved_view(self):
        self.add_pending()
        self.assertEqual(self.db.execute(
            "SELECT count(*) FROM vw_sme_conocimientos_aprobados"
        ).fetchone()[0], 0)

    def test_approval_requires_reviewer_timestamp_reason_and_matching_hash(self):
        self.add_pending()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE sme_conocimientos SET estado='aprobado' WHERE id='k-1'")
        self.db.rollback()
        # Recreate after rollback, which also rolled back the test proposal.
        self.add_pending()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """UPDATE sme_conocimientos SET estado='aprobado',
                   revisado_por_usuario_id='owner', revisado_at_utc='now',
                   motivo_decision='ok', contenido_sha256=?, aprobado_por_usuario_id='owner',
                   aprobado_at_utc='now', aprobado_contenido_sha256=?
                   WHERE id='k-1'""", ("b" * 64, HASH)
            )

    def test_approved_knowledge_is_retrievable_and_audited(self):
        self.add_pending()
        self.approve()
        self.assertEqual(self.db.execute(
            "SELECT id FROM vw_sme_conocimientos_aprobados"
        ).fetchone()[0], "k-1")
        decision = self.db.execute(
            """SELECT estado_anterior, estado_nuevo, actor_usuario_id, motivo, contenido_sha256
               FROM sme_conocimiento_decisiones WHERE conocimiento_id='k-1'"""
        ).fetchone()
        self.assertEqual(decision, ("pendiente_revision", "aprobado", "owner-1", "Verificado", HASH))

    def test_approved_content_cannot_be_edited_or_deleted(self):
        self.add_pending()
        self.approve()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE sme_conocimientos SET payload_json='{}' WHERE id='k-1'"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM sme_conocimientos WHERE id='k-1'")

    def test_rejected_and_archived_records_are_not_retrieved_or_reactivated(self):
        self.add_pending("k-rejected")
        self.db.execute(
            """UPDATE sme_conocimientos SET estado='rechazado',
               revisado_por_usuario_id='owner', revisado_at_utc='now',
               motivo_decision='No verificable', contenido_sha256=?
               WHERE id='k-rejected'""", (HASH,)
        )
        self.assertEqual(self.db.execute(
            "SELECT count(*) FROM vw_sme_conocimientos_aprobados"
        ).fetchone()[0], 0)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE sme_conocimientos SET payload_json='{}' WHERE id='k-rejected'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """UPDATE sme_conocimientos SET estado='aprobado',
                   aprobado_por_usuario_id='owner', aprobado_at_utc='now',
                   aprobado_contenido_sha256=? WHERE id='k-rejected'""", (HASH,)
            )

    def test_approved_version_can_only_be_archived_with_audited_reason(self):
        self.add_pending()
        self.approve()
        self.db.execute(
            """UPDATE sme_conocimientos SET estado='archivado',
               revisado_por_usuario_id='owner', revisado_at_utc='2026-12-06T00:00:00Z',
               motivo_decision='Reemplazado por version nueva'
               WHERE id='k-1'"""
        )
        self.assertEqual(self.db.execute(
            "SELECT count(*) FROM vw_sme_conocimientos_aprobados"
        ).fetchone()[0], 0)
        self.assertEqual(self.db.execute(
            "SELECT count(*) FROM sme_conocimiento_decisiones WHERE conocimiento_id='k-1'"
        ).fetchone()[0], 2)

    def test_decision_history_is_append_only(self):
        self.add_pending()
        self.approve()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE sme_conocimiento_decisiones SET motivo='alterado' WHERE conocimiento_id='k-1'"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM sme_conocimiento_decisiones WHERE conocimiento_id='k-1'")


if __name__ == "__main__":
    unittest.main(verbosity=2)
