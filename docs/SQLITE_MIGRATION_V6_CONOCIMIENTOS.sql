-- SME SQLite migration v6: conocimiento operativo revisable y versionado.
-- Las sugerencias ingresan pendientes; la aprobación es explícita y queda auditada.
CREATE TABLE IF NOT EXISTS sme_conocimientos (
  id TEXT PRIMARY KEY,
  titulo TEXT NOT NULL,
  categoria TEXT NOT NULL DEFAULT 'general',
  estado TEXT NOT NULL DEFAULT 'pendiente_revision',
  version INTEGER NOT NULL DEFAULT 1,
  fuente TEXT,
  creado_por_usuario_id TEXT NOT NULL,
  aprobado_por_usuario_id TEXT,
  aprobado_at_utc TEXT,
  version_anterior_id TEXT,
  created_at_utc TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  revision INTEGER NOT NULL DEFAULT 1,
  updated_at_utc TEXT
);
CREATE INDEX IF NOT EXISTS idx_sme_conocimientos_estado_categoria
  ON sme_conocimientos(estado, categoria, created_at_utc);
INSERT OR IGNORE INTO schema_migrations(version, applied_at_utc, description)
VALUES (6, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'), 'Conocimientos del asistente con revisión y versionado');
INSERT OR REPLACE INTO app_metadata(key, value) VALUES ('schema_version', '6');
PRAGMA user_version = 6;
