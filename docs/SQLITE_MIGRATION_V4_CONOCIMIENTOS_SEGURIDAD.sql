-- SME SQLite migration v4: trazabilidad e integridad de conocimientos del asistente.
-- Aplicar una sola vez después de v3 mediante el gestor de migraciones.
-- La autorización del propietario DEBE validarse también en la capa de aplicación.
-- SQLite local no puede autenticar por sí solo qué persona está detrás de una sesión.

ALTER TABLE sme_conocimientos ADD COLUMN motivo_decision TEXT;
ALTER TABLE sme_conocimientos ADD COLUMN revisado_por_usuario_id TEXT;
ALTER TABLE sme_conocimientos ADD COLUMN revisado_at_utc TEXT;
ALTER TABLE sme_conocimientos ADD COLUMN contenido_sha256 TEXT;
ALTER TABLE sme_conocimientos ADD COLUMN aprobado_contenido_sha256 TEXT;

CREATE TABLE IF NOT EXISTS sme_conocimiento_decisiones (
  id TEXT PRIMARY KEY,
  conocimiento_id TEXT NOT NULL REFERENCES sme_conocimientos(id),
  version INTEGER NOT NULL,
  estado_anterior TEXT,
  estado_nuevo TEXT NOT NULL
    CHECK (estado_nuevo IN ('aprobado','rechazado','archivado')),
  actor_usuario_id TEXT NOT NULL,
  fecha_utc TEXT NOT NULL,
  motivo TEXT NOT NULL CHECK (length(trim(motivo)) > 0),
  contenido_sha256 TEXT NOT NULL,
  datos_json TEXT,
  UNIQUE (conocimiento_id, version, estado_nuevo, fecha_utc)
);

CREATE INDEX IF NOT EXISTS idx_sme_conocimiento_decisiones_id_fecha
  ON sme_conocimiento_decisiones(conocimiento_id, fecha_utc);

-- Vista única recomendada para recuperación. La app no debe consultar la tabla
-- completa para construir el contexto del asistente.
CREATE VIEW IF NOT EXISTS vw_sme_conocimientos_aprobados AS
SELECT id, titulo, categoria, version, fuente, creado_por_usuario_id,
       aprobado_por_usuario_id, aprobado_at_utc, contenido_sha256,
       aprobado_contenido_sha256, payload_json, created_at_utc,
       updated_at_utc, version_anterior_id
FROM sme_conocimientos
WHERE estado = 'aprobado'
  AND contenido_sha256 IS NOT NULL
  AND aprobado_contenido_sha256 = contenido_sha256
  AND aprobado_por_usuario_id IS NOT NULL
  AND aprobado_at_utc IS NOT NULL
  AND motivo_decision IS NOT NULL
  AND length(trim(motivo_decision)) > 0;

-- Toda alta nace pendiente, aunque un cliente manipule el estado enviado.
CREATE TRIGGER IF NOT EXISTS trg_sme_conocimientos_insert_pendiente
BEFORE INSERT ON sme_conocimientos
WHEN NEW.estado <> 'pendiente_revision'
BEGIN
  SELECT RAISE(ABORT, 'Toda propuesta debe ingresar pendiente de revision');
END;

-- Aprobación/rechazo/archivo requieren actor, fecha, motivo y huella.
CREATE TRIGGER IF NOT EXISTS trg_sme_conocimientos_decision_validada
BEFORE UPDATE OF estado ON sme_conocimientos
WHEN NEW.estado <> OLD.estado
BEGIN
  SELECT CASE WHEN NEW.estado NOT IN ('aprobado','rechazado','archivado')
    THEN RAISE(ABORT, 'Transicion de conocimiento no permitida') END;
  SELECT CASE WHEN NEW.revisado_por_usuario_id IS NULL OR length(trim(NEW.revisado_por_usuario_id)) = 0
    THEN RAISE(ABORT, 'Falta identidad del revisor') END;
  SELECT CASE WHEN NEW.revisado_at_utc IS NULL OR length(trim(NEW.revisado_at_utc)) = 0
    THEN RAISE(ABORT, 'Falta fecha de revision UTC') END;
  SELECT CASE WHEN NEW.motivo_decision IS NULL OR length(trim(NEW.motivo_decision)) = 0
    THEN RAISE(ABORT, 'Falta motivo de decision') END;
  SELECT CASE WHEN NEW.contenido_sha256 IS NULL OR length(trim(NEW.contenido_sha256)) <> 64
      OR NEW.contenido_sha256 GLOB '*[^0-9a-fA-F]*'
    THEN RAISE(ABORT, 'Huella SHA-256 invalida o ausente') END;
  SELECT CASE WHEN NEW.estado = 'aprobado' AND (
      NEW.titulo <> OLD.titulo OR NEW.categoria <> OLD.categoria OR
      NEW.fuente IS NOT OLD.fuente OR NEW.payload_json <> OLD.payload_json OR
      NEW.version <> OLD.version
    ) THEN RAISE(ABORT, 'No se puede editar el contenido al aprobarlo; cree una nueva version pendiente') END;
  SELECT CASE WHEN NEW.estado = 'aprobado' AND (
      NEW.aprobado_por_usuario_id IS NULL OR
      NEW.aprobado_at_utc IS NULL OR
      NEW.aprobado_contenido_sha256 IS NULL OR
      NEW.aprobado_contenido_sha256 <> NEW.contenido_sha256
    )
    THEN RAISE(ABORT, 'Aprobacion sin identidad, fecha o huella coincidente') END;
  SELECT CASE WHEN OLD.estado IN ('rechazado','archivado')
    THEN RAISE(ABORT, 'Una decision final no se puede reactivar') END;
  SELECT CASE WHEN OLD.estado = 'aprobado' AND NEW.estado <> 'archivado'
    THEN RAISE(ABORT, 'Una version aprobada solo puede archivarse') END;
  SELECT CASE WHEN NEW.estado = 'aprobado' AND (
      NEW.revisado_por_usuario_id <> NEW.aprobado_por_usuario_id OR
      NEW.revisado_at_utc <> NEW.aprobado_at_utc
    ) THEN RAISE(ABORT, 'La identidad y fecha de aprobacion deben coincidir con la revision') END;
END;

-- Una versión con decisión final es inmutable. Las correcciones se presentan
-- como nueva fila pendiente vinculada mediante version_anterior_id.
CREATE TRIGGER IF NOT EXISTS trg_sme_conocimientos_aprobado_inmutable
BEFORE UPDATE OF titulo, categoria, version, fuente, creado_por_usuario_id,
                 contenido_sha256, aprobado_contenido_sha256, payload_json,
                 version_anterior_id, created_at_utc
ON sme_conocimientos
WHEN OLD.estado IN ('aprobado','rechazado','archivado')
BEGIN
  SELECT RAISE(ABORT, 'La version revisada es inmutable; cree una nueva propuesta');
END;

-- Si una fila aprobada se archiva, deja de aparecer en la vista, pero no se
-- altera su contenido ni se borra su historial.
CREATE TRIGGER IF NOT EXISTS trg_sme_conocimientos_no_borrar
BEFORE DELETE ON sme_conocimientos
BEGIN
  SELECT RAISE(ABORT, 'Los conocimientos se conservan; use estado archivado');
END;

-- El historial de decisiones es de solo agregado.
CREATE TRIGGER IF NOT EXISTS trg_sme_conocimiento_decisiones_no_update
BEFORE UPDATE ON sme_conocimiento_decisiones
BEGIN
  SELECT RAISE(ABORT, 'El historial de decisiones no se puede modificar');
END;
CREATE TRIGGER IF NOT EXISTS trg_sme_conocimiento_decisiones_no_delete
BEFORE DELETE ON sme_conocimiento_decisiones
BEGIN
  SELECT RAISE(ABORT, 'El historial de decisiones no se puede eliminar');
END;

-- Registrar automáticamente cada decisión de estado usando la identidad
-- autenticada y los metadatos que la app entrega tras autorizar al propietario.
CREATE TRIGGER IF NOT EXISTS trg_sme_conocimientos_registrar_decision
AFTER UPDATE OF estado ON sme_conocimientos
WHEN NEW.estado <> OLD.estado
BEGIN
  INSERT INTO sme_conocimiento_decisiones (
    id, conocimiento_id, version, estado_anterior, estado_nuevo,
    actor_usuario_id, fecha_utc, motivo, contenido_sha256, datos_json
  ) VALUES (
    lower(hex(randomblob(16))), NEW.id, NEW.version, OLD.estado, NEW.estado,
    NEW.revisado_por_usuario_id, NEW.revisado_at_utc, NEW.motivo_decision,
    NEW.contenido_sha256, NULL
  );
END;

INSERT OR IGNORE INTO schema_migrations(version, applied_at_utc, description)
VALUES (4, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
        'Trazabilidad, huellas de contenido y proteccion de conocimientos del asistente');
UPDATE app_metadata SET value = '4' WHERE key = 'schema_version';
UPDATE app_metadata SET value = 'sqlite-active-v4' WHERE key = 'migration_status';
PRAGMA user_version = 4;
