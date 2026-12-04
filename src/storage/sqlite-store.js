import { Capacitor } from '@capacitor/core';
import { CapacitorSQLite, SQLiteConnection } from '@capacitor-community/sqlite';
import schemaSQL from '../../docs/SQLITE_SCHEMA.sql?raw';
import migrationV3SQL from '../../docs/SQLITE_MIGRATION_V3_TAREAS_AVISOS.sql?raw';
import migrationV4SQL from '../../docs/SQLITE_MIGRATION_V4_SYNC_VERSION_VECTORS.sql?raw';
import migrationV5SQL from '../../docs/SQLITE_MIGRATION_V5_PEDIDOS_REPUESTOS.sql?raw';
import migrationV6SQL from '../../docs/SQLITE_MIGRATION_V6_CONOCIMIENTOS.sql?raw';
import { normalizeVersionVector, incrementVersionVector, compareVersionVectors, mergeVersionVectors } from './sync-version-vector.js';

const DATABASE_NAME = 'sme_taller';
const COLLECTIONS = [
  'clientes', 'vehiculos', 'trabajos', 'presupuestos', 'movimientos',
  'eventos', 'recepciones', 'diagnosticos', 'cuentas', 'asistencias', 'terceros', 'trabajosExternos', 'configHorarios',
  'tareas', 'avisos', 'solicitudesGasto', 'pedidosRepuestos', 'conocimientos'
];

const TABLES = {
  clientes: {
    table: 'clientes',
    fields: r => ({ nombre: r.nombre ?? '', documento: r.documento ?? null, telefono: r.telefono ?? null, email: r.email ?? null })
  },
  vehiculos: {
    table: 'vehiculos',
    fields: r => ({ cliente_id: ref(r.clienteId), patente: r.patente ?? null, marca: r.marca ?? null, modelo: r.modelo ?? null, anio: r.anio == null ? null : String(r.anio), kilometros: r.kilometros == null ? null : String(r.kilometros) })
  },
  trabajos: {
    table: 'trabajos',
    fields: r => ({ numero: r.numero ?? null, cliente_id: ref(r.clienteId), vehiculo_id: ref(r.vehiculoId), estado: r.estado ?? null, fecha: r.fecha ?? null })
  },
  presupuestos: {
    table: 'presupuestos',
    fields: r => ({ numero: r.numero ?? null, trabajo_id: ref(r.trabajoId), cliente_id: ref(r.clienteId), vehiculo_id: ref(r.vehiculoId), estado: r.estado ?? null, fecha: r.fecha ?? null, mano_obra_centavos: cents(r.manoObra), repuestos_centavos: cents(r.repuestos), importe_centavos: cents(r.importe) })
  },
  movimientos: {
    table: 'movimientos',
    fields: r => ({ fecha: r.fecha ?? null, hora: r.hora ?? null, tipo: r.tipo ?? null, concepto: r.concepto ?? null, cliente_id: ref(r.clienteId), trabajo_id: ref(r.trabajoId), cuenta_id: ref(r.cuentaId), pago_id: ref(r.pagoId), importe_centavos: cents(r.importe), comision_centavos: cents(r.comision), importe_neto_centavos: cents(r.importeNeto), medio_pago: r.medioPago ?? null, acreditacion: r.acreditacion ?? null })
  },
  eventos: {
    table: 'eventos',
    fields: r => ({ fecha: r.fecha ?? null, hora: r.hora ?? null, cliente_id: ref(r.clienteId), vehiculo_id: ref(r.vehiculoId), trabajo_id: ref(r.trabajoId) })
  },
  recepciones: {
    table: 'recepciones',
    fields: r => ({ fecha: r.fecha ?? null, hora: r.hora ?? null, cliente_id: ref(r.clienteId), vehiculo_id: ref(r.vehiculoId), trabajo_id: ref(r.trabajoId) })
  },
  diagnosticos: {
    table: 'diagnosticos',
    fields: r => ({ fecha: r.fecha ?? null, cliente_id: ref(r.clienteId), vehiculo_id: ref(r.vehiculoId), trabajo_id: ref(r.trabajoId) })
  },
  cuentas: {
    table: 'cuentas',
    fields: r => ({ tipo: r.tipo ?? null, tercero: r.tercero ?? null, concepto: r.concepto ?? null, cliente_id: ref(r.clienteId), trabajo_id: ref(r.trabajoId), importe_centavos: cents(r.importe) })
  },
  asistencias: { table: 'asistencias', fields: r => ({ user_id: ref(r.userId), fecha: r.fecha ?? null, entrada: r.entrada ?? null, salida: r.salida ?? null }) },
  terceros: { table: 'terceros', fields: r => ({ nombre: r.nombre ?? '', oficio: r.oficio ?? null, telefono: r.telefono ?? null, cuit: r.cuit ?? null }) },
  trabajosExternos: { table: 'trabajos_externos', fields: r => ({ tercero_id: ref(r.terceroId), fecha: r.fecha ?? null, entrada: r.entrada ?? null, salida: r.salida ?? null, total_centavos: cents(r.total), estado_pago: r.estadoPago ?? null }) },
  configHorarios: { table: 'config_horarios', fields: r => ({ user_id: ref(r.userId), entrada: r.entrada ?? null, salida: r.salida ?? null }) },
  tareas: {
    table: 'sme_tareas',
    fields: r => ({
      titulo: r.titulo ?? 'Tarea sin título', descripcion: r.descripcion ?? '', categoria: r.categoria ?? 'general',
      creada_por_usuario_id: ref(r.creadaPorUsuarioId) ?? 'sme-legacy', responsable_usuario_id: ref(r.responsableUsuarioId),
      equipo_id: ref(r.equipoId), estado: r.estado ?? 'pendiente_aceptacion', prioridad: r.prioridad ?? 'normal',
      prioridad_motivo: r.prioridadMotivo ?? null, prioridad_actualizada_por: ref(r.prioridadActualizadaPor),
      prioridad_actualizada_at_utc: r.prioridadActualizadaAt ?? null, fecha_inicio_prevista: r.fechaInicioPrevista ?? null,
      fecha_limite: r.fechaLimite ?? null, fecha_inicio_real_utc: r.fechaInicioReal ?? null, fecha_cierre_utc: r.fechaCierre ?? null,
      requiere_revision: r.requiereRevision ? 1 : 0, revisada_por_usuario_id: ref(r.revisadaPor),
      resultado_revision: r.resultadoRevision ?? null, referencia_tipo: r.referenciaTipo ?? null, referencia_id: ref(r.referenciaId),
      created_at_utc: r.createdAt ?? new Date().toISOString(), deleted_at_utc: r.deletedAt ?? null
    })
  },
  avisos: {
    table: 'sme_avisos',
    fields: r => ({
      titulo: r.titulo ?? 'Aviso sin título', detalle: r.detalle ?? '', categoria: r.categoria ?? 'otro',
      creado_por_usuario_id: ref(r.creadoPorUsuarioId) ?? 'sme-legacy', sector_origen: r.sectorOrigen ?? null,
      requiere_gasto: r.requiereGasto ?? 'por_determinar', impacto_operativo: r.impactoOperativo ?? 'normal',
      riesgo_seguridad: r.riesgoSeguridad ?? 'sin_evaluar', prioridad: r.prioridad ?? 'normal', estado: r.estado ?? 'abierto',
      responsable_actual_usuario_id: ref(r.responsableActualUsuarioId), referencia_tipo: r.referenciaTipo ?? null,
      referencia_id: ref(r.referenciaId), resolucion_propuesta: r.resolucionPropuesta ?? null,
      resolucion_real: r.resolucionReal ?? null, resultado: r.resultado ?? null, created_at_utc: r.createdAt ?? new Date().toISOString(),
      resolved_at_utc: r.resolvedAt ?? null, closed_at_utc: r.closedAt ?? null, deleted_at_utc: r.deletedAt ?? null
    })
  },
  pedidosRepuestos: {
    table: 'sme_pedidos_repuestos',
    fields: r => ({ titulo: r.titulo ?? 'Pedido de repuestos', cliente_id: ref(r.clienteId), vehiculo_id: ref(r.vehiculoId), trabajo_id: ref(r.trabajoId), estado: r.estado ?? 'pendiente', created_at_utc: r.createdAt ?? new Date().toISOString(), updated_at_utc: r.updatedAt ?? new Date().toISOString() })
  },
  conocimientos: {
    table: 'sme_conocimientos',
    fields: r => ({
      titulo: r.titulo ?? 'Conocimiento sin título',
      categoria: r.categoria ?? 'general',
      estado: r.estado ?? 'pendiente_revision',
      version: Number.isInteger(Number(r.version)) && Number(r.version) > 0 ? Number(r.version) : 1,
      fuente: r.fuente ?? null,
      creado_por_usuario_id: ref(r.creadoPorUsuarioId) ?? 'sme-legacy',
      aprobado_por_usuario_id: ref(r.aprobadoPorUsuarioId),
      aprobado_at_utc: r.aprobadoAt ?? null,
      version_anterior_id: ref(r.versionAnteriorId),
      created_at_utc: r.createdAt ?? new Date().toISOString()
    })
  },
  solicitudesGasto: {
    table: 'sme_solicitudes_gasto',
    fields: r => ({
      aviso_id: ref(r.avisoId), tarea_id: ref(r.tareaId),
      solicitante_usuario_id: ref(r.solicitanteUsuarioId) ?? 'sme-legacy', concepto: r.concepto ?? 'Gasto sin concepto',
      proveedor: r.proveedor ?? null, importe_estimado_centavos: cents(r.importeEstimado),
      importe_final_centavos: cents(r.importeFinal), moneda: 'ARS', estado: r.estado ?? 'pendiente',
      autorizador_usuario_id: ref(r.autorizadorUsuarioId), autorizacion_at_utc: r.autorizacionAt ?? null,
      limite_autorizado_centavos: cents(r.limiteAutorizado), condiciones_autorizacion: r.condicionesAutorizacion ?? null,
      ejecutor_usuario_id: ref(r.ejecutorUsuarioId), ejecutada_at_utc: r.ejecutadaAt ?? null,
      comprobante_ref: r.comprobanteRef ?? null, verificador_usuario_id: ref(r.verificadorUsuarioId),
      verificada_at_utc: r.verificadaAt ?? null, motivo_decision: r.motivoDecision ?? null,
      created_at_utc: r.createdAt ?? new Date().toISOString()
    })
  }
};

function ref(value) {
  return value === undefined || value === null || String(value).trim() === '' ? null : String(value);
}

function cents(value) {
  if (value === undefined || value === null || value === '') return null;
  if (typeof value === 'number') {
    if (!Number.isFinite(value)) return null;
    return Math.round(value * 100);
  }
  const raw = String(value).trim();
  if (!raw) return null;
  let normalized;
  if (/^-?\d+(\.\d+)?$/.test(raw)) normalized = raw;
  else normalized = raw.replace(/\./g, '').replace(',', '.');
  const number = Number(normalized);
  if (!Number.isFinite(number)) throw new Error('Importe inválido: ' + raw);
  return Math.round(number * 100);
}

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function normalizeSnapshot(value, emptyDB) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('La base de datos no tiene un formato válido.');
  const result = { ...emptyDB() };
  for (const key of COLLECTIONS) {
    if (value[key] !== undefined && !Array.isArray(value[key])) {
      throw new Error('La lista ' + key + ' del respaldo no es válida.');
    }
    result[key] = Array.isArray(value[key]) ? value[key] : [];
  }
  return result;
}

function validateSnapshot(snapshot) {
  for (const key of COLLECTIONS) {
    const seen = new Set();
    for (let index = 0; index < snapshot[key].length; index += 1) {
      const record = snapshot[key][index];
      if (!record || typeof record !== 'object' || Array.isArray(record)) {
        throw new Error('Hay un registro inválido en ' + key + ' (posición ' + (index + 1) + ').');
      }
      if (record.id === undefined || record.id === null || String(record.id).trim() === '') {
        throw new Error('Hay un registro sin identificador en ' + key + ' (posición ' + (index + 1) + '). No se modificó la base.');
      }
      const id = String(record.id);
      if (seen.has(id)) {
        throw new Error('Hay un identificador duplicado en ' + key + ': ' + id + '. No se modificó la base.');
      }
      seen.add(id);
      JSON.stringify(record);
    }
  }
}

function sqlError(result, action) {
  if (result?.changes?.changes === -1 && result?.message) {
    throw new Error(action + ': ' + result.message);
  }
}

function cloneEmpty(emptyDB) {
  return normalizeSnapshot(emptyDB(), emptyDB);
}

export async function openSMEStorage(storageKey) {
  const isNative = Capacitor.isNativePlatform();

  if (!isNative) {
    return {
      isNative: false,
      async load(emptyDB) {
        try {
          const raw = localStorage.getItem(storageKey);
          if (!raw) return emptyDB();
          return normalizeSnapshot(JSON.parse(raw), emptyDB);
        } catch (error) {
          console.error('No se pudo leer el almacenamiento web:', error);
          throw new Error('No se pudieron leer los datos guardados en este navegador.');
        }
      },
      async save(snapshot) {
        localStorage.setItem(storageKey, JSON.stringify(snapshot));
      },
      async saveWithActivityEvents(snapshot, events = []) {
        const auditKey = 'sme_private_activity_v1';
        const previousSnapshot = localStorage.getItem(storageKey);
        const previousAudit = localStorage.getItem(auditKey);
        try {
          const normalized = normalizeSnapshot(clone(snapshot), () => Object.fromEntries(COLLECTIONS.map(key => [key, []])));
          localStorage.setItem(storageKey, JSON.stringify(normalized));
          const result = await this.importLegacyActivityEvents(events);
          return { imported: Number(result?.imported || 0), checked: events.length };
        } catch (error) {
          try {
            if (previousSnapshot === null) localStorage.removeItem(storageKey);
            else localStorage.setItem(storageKey, previousSnapshot);
            if (previousAudit === null) localStorage.removeItem(auditKey);
            else localStorage.setItem(auditKey, previousAudit);
          } catch (_) {}
          throw error;
        }
      },
      async importLegacyActivityEvents(events = []) {
        const key = 'sme_private_activity_v1';
        let current = [];
        try { current = JSON.parse(localStorage.getItem(key) || '[]'); } catch (_) {}
        const byId = new Map((Array.isArray(current) ? current : []).map(item => [String(item.id), item]));
        for (const event of events) {
          if (event && event.id != null) byId.set(String(event.id), event);
        }
        localStorage.setItem(key, JSON.stringify([...byId.values()].slice(-5000)));
        return { imported: events.length };
      },
      async appendActivityEvent(event) {
        const key = 'sme_private_activity_v1';
        let current = [];
        try { current = JSON.parse(localStorage.getItem(key) || '[]'); } catch (_) {}
        const rows = Array.isArray(current) ? current : [];
        const now = event.time || new Date().toISOString();
        if (event.recordId) {
          for (const item of rows) {
            if (item.kind === 'business' && String(item.recordId || '') === String(event.recordId) && item.requiresAttention && item.status === 'pendiente') {
              item.status = 'resuelto'; item.resolvedAt = now;
            }
          }
        }
        if (!rows.some(item => String(item.id) === String(event.id))) rows.unshift(event);
        localStorage.setItem(key, JSON.stringify(rows.slice(0, 5000)));
        return true;
      },
      async listActivityEvents() {
        try {
          const rows = JSON.parse(localStorage.getItem('sme_private_activity_v1') || '[]');
          return Array.isArray(rows) ? rows.filter(item => item && item.kind === 'business') : [];
        } catch (_) { return []; }
      }
    };
  }

  const sqlite = new SQLiteConnection(CapacitorSQLite);
  let connection;
  const consistency = await sqlite.checkConnectionsConsistency();
  const existing = await sqlite.isConnection(DATABASE_NAME, false);

  if (consistency.result && existing.result) {
    connection = await sqlite.retrieveConnection(DATABASE_NAME, false);
  } else {
    if (existing.result) {
      try { await sqlite.closeConnection(DATABASE_NAME, false); } catch (_) {}
    }
    connection = await sqlite.createConnection(DATABASE_NAME, false, 'no-encryption', 1, false);
  }

  const opened = await connection.isDBOpen();
  if (!opened.result) await connection.open();
  const schemaResult = await connection.execute(schemaSQL);
  sqlError(schemaResult, 'No se pudo crear la estructura SQLite');
  const migrationResult = await connection.execute(migrationV3SQL);
  sqlError(migrationResult, 'No se pudo actualizar la estructura SQLite a la versión 3');
  const migrationV4Result = await connection.execute(migrationV4SQL);
  sqlError(migrationV4Result, 'No se pudo actualizar la estructura SQLite a la versión 4');
  const migrationV5Result = await connection.execute(migrationV5SQL);
  sqlError(migrationV5Result, 'No se pudo actualizar la estructura SQLite a la versión 5');
  const migrationV6Result = await connection.execute(migrationV6SQL);
  sqlError(migrationV6Result, 'No se pudo actualizar la estructura SQLite a la versión 6');

  const syncChangeColumns = await connection.query('PRAGMA table_info(cambios_sync)');
  if (!(syncChangeColumns.values || []).some(column => String(column.name) === 'version_vector_json')) {
    const altered = await connection.execute('ALTER TABLE cambios_sync ADD COLUMN version_vector_json TEXT');
    sqlError(altered, 'No se pudo agregar el vector de versiones al registro de sincronización');
  }

  const conflictColumns = await connection.query('PRAGMA table_info(conflictos_sync)');
  const knownConflictColumns = new Set((conflictColumns.values || []).map(column => String(column.name)));
  for (const [column, definition] of [['paquete_id', 'TEXT'], ['dispositivo_origen', 'TEXT']]) {
    if (!knownConflictColumns.has(column)) {
      const altered = await connection.execute('ALTER TABLE conflictos_sync ADD COLUMN ' + column + ' ' + definition);
      sqlError(altered, 'No se pudo ampliar el historial de conflictos (' + column + ')');
    }
  }

  // Compatibilidad defensiva: las tablas nuevas de tareas/avisos/gastos también
  // participan del lector y escritor genérico, que requiere una columna revision.
  // En instalaciones que ya tenían v3, CREATE TABLE IF NOT EXISTS no agrega
  // columnas ausentes; comprobarlas evita bloquear el inicio y conserva payload_json.
  for (const key of COLLECTIONS) {
    const table = TABLES[key].table;
    const info = await connection.query('PRAGMA table_info(' + table + ')');
    const columns = new Set((info.values || []).map(column => String(column.name)));
    if (!columns.has('revision')) {
      const altered = await connection.execute(
        'ALTER TABLE ' + table + ' ADD COLUMN revision INTEGER NOT NULL DEFAULT 1'
      );
      sqlError(altered, 'No se pudo completar la columna revision de ' + table);
    }
  }

  let lastSnapshot = cloneEmpty(() => Object.fromEntries(COLLECTIONS.map(k => [k, []])));
  let revisions = Object.fromEntries(COLLECTIONS.map(k => [k, new Map()]));
  let saveQueue = Promise.resolve();

  async function readSnapshot(emptyDB) {
    const out = emptyDB();
    const nextRevisions = Object.fromEntries(COLLECTIONS.map(k => [k, new Map()]));
    for (const key of COLLECTIONS) {
      const table = TABLES[key].table;
      const result = await connection.query('SELECT id, payload_json, revision FROM ' + table + ' ORDER BY rowid');
      out[key] = (result.values || []).map(row => {
        nextRevisions[key].set(String(row.id), Number(row.revision) || 1);
        return JSON.parse(row.payload_json);
      });
    }
    lastSnapshot = clone(out);
    revisions = nextRevisions;
    return out;
  }

  async function run(statement, values = []) {
    const result = await connection.run(statement, values, false);
    sqlError(result, 'No se pudo guardar la información');
    return result;
  }

  function activityRow(event) {
    if (event?.kind !== 'business') return null;
    const id = ref(event?.id);
    if (!id) return null;
    const at = event.time || event.fecha || new Date().toISOString();
    return [
      id, 'actividad', String(event.recordId || id),
      String(event.action || 'Movimiento importante'),
      String(event.userId || 'sme-legacy'),
      null, event.previous || null, event.current || null,
      event.detail || null, JSON.stringify({ ...event, kind: 'business' }), at
    ];
  }

  async function insertActivityEvents(events = []) {
    let imported = 0;
    for (const event of events) {
      const values = activityRow(event);
      if (!values) continue;
      const result = await run(
        'INSERT OR IGNORE INTO sme_auditoria (id, entidad_tipo, entidad_id, accion, usuario_id, dispositivo_id, estado_anterior, estado_nuevo, motivo, datos_json, created_at_utc) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        values
      );
      if (Number(result?.changes?.changes || 0) > 0) imported++;
    }
    return imported;
  }

  async function importLegacyActivityEvents(events = []) {
    const operation = saveQueue.then(async () => {
      await connection.beginTransaction();
      try {
        const imported = await insertActivityEvents(events);
        await connection.commitTransaction();
        return { imported, checked: events.length };
      } catch (error) {
        try { await connection.rollbackTransaction(); } catch (_) {}
        throw error;
      }
    });
    saveQueue = operation.catch(() => {});
    return operation;
  }

  async function appendActivityEvent(event) {
    if (!event || !ref(event.id)) throw new Error('El movimiento de actividad no tiene identificador.');
    const operation = saveQueue.then(async () => {
      await connection.beginTransaction();
      try {
        const now = event.time || new Date().toISOString();
        const recordId = ref(event.recordId);
        if (recordId) {
          const previousRows = await connection.query(
            "SELECT id, datos_json FROM sme_auditoria WHERE entidad_tipo = 'actividad' AND entidad_id = ?",
            [recordId]
          );
          const resolvedRows = await connection.query(
            "SELECT entidad_id FROM sme_auditoria WHERE entidad_tipo = 'actividad_resolucion'"
          );
          const alreadyResolved = new Set((resolvedRows.values || []).map(row => String(row.entidad_id)));
          for (const row of (previousRows.values || [])) {
            let previous;
            try { previous = JSON.parse(row.datos_json || '{}'); } catch (_) { continue; }
            if (alreadyResolved.has(String(row.id)) || !previous.requiresAttention || previous.status !== 'pendiente') continue;
            const resolutionId = 'activity-resolved:' + String(row.id) + ':' + String(event.id);
            const resolution = {
              id: resolutionId, kind: 'activity_resolution', targetEventId: String(row.id),
              userId: String(event.userId || 'sme-legacy'),
              userName: String(event.userName || 'Usuario'), time: now,
              action: 'Atención resuelta', detail: 'Resuelto por un movimiento posterior del mismo registro.'
            };
            await run(
              'INSERT OR IGNORE INTO sme_auditoria (id, entidad_tipo, entidad_id, accion, usuario_id, dispositivo_id, motivo, datos_json, created_at_utc) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
              [resolutionId, 'actividad_resolucion', String(row.id), 'atencion_resuelta', resolution.userId, null, resolution.detail, JSON.stringify(resolution), now]
            );
          }
        }
        const values = activityRow(event);
        await run(
          'INSERT OR IGNORE INTO sme_auditoria (id, entidad_tipo, entidad_id, accion, usuario_id, dispositivo_id, estado_anterior, estado_nuevo, motivo, datos_json, created_at_utc) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
          values
        );
        await connection.commitTransaction();
        return true;
      } catch (error) {
        try { await connection.rollbackTransaction(); } catch (_) {}
        throw error;
      }
    });
    saveQueue = operation.catch(() => {});
    return operation;
  }

  async function listActivityEvents() {
    await saveQueue;
    const result = await connection.query(
      "SELECT id, datos_json FROM sme_auditoria WHERE entidad_tipo IN ('actividad', 'actividad_resolucion') ORDER BY created_at_utc DESC, rowid DESC"
    );
    const resolved = new Map();
    const events = [];
    for (const row of (result.values || [])) {
      let data;
      try { data = JSON.parse(row.datos_json || '{}'); } catch (_) { continue; }
      if (data.kind === 'activity_resolution' || data.targetEventId) {
        if (data.targetEventId) resolved.set(String(data.targetEventId), data.time || null);
      } else if (data.kind === 'business') {
        events.push({ ...data, id: String(row.id) });
      }
    }
    return events.map(event => resolved.has(String(event.id)) && event.requiresAttention
      ? { ...event, status: 'resuelto', resolvedAt: resolved.get(String(event.id)) || event.resolvedAt || null }
      : event);
  }

  async function getDeviceId() {
    const result = await connection.query("SELECT value FROM app_metadata WHERE key = 'device_id'");
    const existingId = result.values?.[0]?.value;
    if (existingId) return String(existingId);

    const generatedId = globalThis.crypto?.randomUUID
      ? globalThis.crypto.randomUUID()
      : 'device-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2);
    await run("INSERT OR IGNORE INTO app_metadata(key, value) VALUES ('device_id', ?)", [generatedId]);
    const saved = await connection.query("SELECT value FROM app_metadata WHERE key = 'device_id'");
    if (!saved.values?.[0]?.value) throw new Error('No se pudo establecer el identificador de este dispositivo.');
    return String(saved.values[0].value);
  }

  async function readEntityVersion(key, id) {
    const result = await connection.query('SELECT version_vector_json, deleted_at_utc FROM sync_entity_versions WHERE entidad_tipo = ? AND entidad_id = ?', [key, String(id)]);
    const row = result.values?.[0];
    if (!row) return { vector: {}, deletedAt: null, known: false };
    let vector = {};
    if (row.version_vector_json) {
      try { vector = normalizeVersionVector(JSON.parse(row.version_vector_json)); }
      catch (_) { throw new Error('El historial de versiones de sincronización está dañado para ' + key + ':' + id + '.'); }
    }
    return { vector, deletedAt: row.deleted_at_utc ?? null, known: true };
  }

  async function advanceEntityVersion(key, id, deviceId, deletedAt = null) {
    const current = await readEntityVersion(key, id);
    const vector = incrementVersionVector(current.vector, deviceId);
    await run('INSERT INTO sync_entity_versions (entidad_tipo, entidad_id, version_vector_json, deleted_at_utc, updated_at_utc) VALUES (?, ?, ?, ?, ?) ON CONFLICT(entidad_tipo, entidad_id) DO UPDATE SET version_vector_json = excluded.version_vector_json, deleted_at_utc = excluded.deleted_at_utc, updated_at_utc = excluded.updated_at_utc', [key, String(id), JSON.stringify(vector), deletedAt, new Date().toISOString()]);
    return vector;
  }

  async function sha256Hex(value) {
    if (!globalThis.crypto?.subtle || typeof TextEncoder === 'undefined') {
      throw new Error('Este dispositivo no dispone de SHA-256 para validar el paquete de sincronización.');
    }
    const bytes = new TextEncoder().encode(value);
    const digest = await globalThis.crypto.subtle.digest('SHA-256', bytes);
    return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('');
  }

  async function validateSyncPackage(input) {
    let pkg = input;
    if (typeof pkg === 'string') {
      try { pkg = JSON.parse(pkg); } catch (_) { throw new Error('El archivo no contiene JSON válido.'); }
    }
    if (!pkg || typeof pkg !== 'object' || Array.isArray(pkg)) throw new Error('El paquete debe ser un objeto JSON.');
    if (pkg.formato !== 'SME_SYNC_PACKAGE' || pkg.version_formato !== 1 || pkg.tipo !== 'incremental') {
      throw new Error('El formato o la versión del paquete SME no son compatibles.');
    }
    for (const field of ['package_id', 'dispositivo_origen', 'creado_at_utc', 'sha256_hex']) {
      if (typeof pkg[field] !== 'string' || !pkg[field].trim()) throw new Error('Falta un campo obligatorio del paquete: ' + field);
    }
    if (!/^[a-f0-9]{64}$/i.test(pkg.sha256_hex)) throw new Error('La huella SHA-256 del paquete no tiene un formato válido.');
    if (!Array.isArray(pkg.cambios)) throw new Error('La lista de cambios del paquete no es válida.');
    const allowedOperations = new Set(['INSERT', 'UPDATE', 'DELETE']);
    const seen = new Set();
    const changes = pkg.cambios.map((change, index) => {
      if (!change || typeof change !== 'object' || Array.isArray(change)) throw new Error('El cambio número ' + (index + 1) + ' no es válido.');
      for (const field of ['change_id', 'entidad_tipo', 'entidad_id', 'operacion', 'dispositivo_id', 'fecha_utc']) {
        if (typeof change[field] !== 'string' || !change[field].trim()) throw new Error('Falta ' + field + ' en el cambio número ' + (index + 1) + '.');
      }
      if (!Object.prototype.hasOwnProperty.call(TABLES, change.entidad_tipo)) throw new Error('El paquete contiene una entidad no permitida: ' + change.entidad_tipo);
      if (!allowedOperations.has(change.operacion)) throw new Error('Operación no permitida en el cambio número ' + (index + 1) + '.');
      if (!Number.isSafeInteger(Number(change.revision)) || Number(change.revision) < 1) throw new Error('Revisión no válida en el cambio número ' + (index + 1) + '.');
      if (change.revision_base !== null && change.revision_base !== undefined && (!Number.isSafeInteger(Number(change.revision_base)) || Number(change.revision_base) < 0)) {
        throw new Error('Revisión base no válida en el cambio número ' + (index + 1) + '.');
      }
      if (seen.has(change.change_id)) throw new Error('El paquete contiene identificadores de cambio duplicados.');
      seen.add(change.change_id);
      if (change.operacion !== 'DELETE' && (!change.payload || typeof change.payload !== 'object' || Array.isArray(change.payload) || String(change.payload.id) !== change.entidad_id)) {
        throw new Error('El contenido del cambio no coincide con su identificador.');
      }
      let versionVector;
      if (Object.prototype.hasOwnProperty.call(change, 'version_vector') && change.version_vector != null) {
        try { versionVector = normalizeVersionVector(change.version_vector); }
        catch (_) { throw new Error('El vector de versiones no es válido en el cambio número ' + (index + 1) + '.'); }
      }
      return {
        change_id: change.change_id, entidad_tipo: change.entidad_tipo, entidad_id: change.entidad_id,
        operacion: change.operacion, revision_base: change.revision_base ?? null, revision: Number(change.revision),
        dispositivo_id: change.dispositivo_id, fecha_utc: change.fecha_utc, payload: change.payload ?? null,
        ...(versionVector ? { version_vector: versionVector } : {})
      };
    });
    const unsignedPackage = {
      formato: pkg.formato, version_formato: pkg.version_formato, package_id: pkg.package_id,
      dispositivo_origen: pkg.dispositivo_origen, creado_at_utc: pkg.creado_at_utc, tipo: pkg.tipo, cambios: changes
    };
    const calculatedHash = await sha256Hex(JSON.stringify(unsignedPackage));
    if (calculatedHash.toLowerCase() !== pkg.sha256_hex.toLowerCase()) throw new Error('La huella SHA-256 no coincide. El paquete pudo haber sido alterado o dañado.');
    return {
      valido: true, package_id: pkg.package_id, dispositivo_origen: pkg.dispositivo_origen,
      creado_at_utc: pkg.creado_at_utc, cambios: changes.length, sha256_hex: calculatedHash,
      advertencia: 'Paquete validado únicamente. No se aplicaron cambios a la base local.'
    };
  }


  async function inspectSyncPackage(input) {
    const validated = await validateSyncPackage(input);
    let pkg = input;
    if (typeof pkg === 'string') pkg = JSON.parse(pkg);
    const plan = { nuevas: 0, actualizables: 0, eliminaciones: 0, ya_recibidos: 0, obsoletas: 0, conflictos: [] };
    const entityStates = new Map();
    const blockedEntities = new Set();
    const packageReceipt = await connection.query('SELECT COUNT(*) AS total FROM cambios_recibidos WHERE package_id = ?', [pkg.package_id]);
    const receivedCount = Number(packageReceipt.values?.[0]?.total || 0);
    if (receivedCount >= pkg.cambios.length) {
      plan.paquete_ya_recibido = true;
      plan.ya_recibidos = pkg.cambios.length;
      return { ...validated, plan, listo_para_aplicar: false, solo_analisis: true, advertencia: 'Este paquete ya fue recibido anteriormente. No se aplicaron cambios ni se modificó la base local.' };
    }

    for (const change of pkg.cambios) {
      const entityKey = change.entidad_tipo + ':' + change.entidad_id;
      if (blockedEntities.has(entityKey)) continue;

      const received = await connection.query('SELECT change_id FROM cambios_recibidos WHERE change_id = ?', [change.change_id]);
      if (received.values?.length) { plan.ya_recibidos++; continue; }

      let state = entityStates.get(entityKey);
      if (!state) {
        const config = TABLES[change.entidad_tipo];
        const localResult = await connection.query('SELECT id, revision, payload_json FROM ' + config.table + ' WHERE id = ?', [change.entidad_id]);
        const local = localResult.values?.[0] || null;
        const localVersion = await readEntityVersion(change.entidad_tipo, change.entidad_id);
        state = {
          exists: Boolean(local),
          revision: local ? Number(local.revision) || 0 : 0,
          vector: localVersion.vector,
          known: localVersion.known
        };
        entityStates.set(entityKey, state);
      }

      const addConflict = (reason) => {
        plan.conflictos.push({
          change_id: change.change_id,
          entidad_tipo: change.entidad_tipo,
          entidad_id: change.entidad_id,
          motivo: reason
        });
        blockedEntities.add(entityKey);
      };

      if (change.operacion === 'INSERT') {
        if (state.exists) {
          addConflict('El registro ya existe en este dispositivo.');
        } else if (!change.version_vector) {
          addConflict('El paquete no contiene un vector causal; requiere revisión manual antes de aplicarse.');
        } else if (state.known) {
          const relation = compareVersionVectors(change.version_vector, state.vector);
          if (relation === 'dominates') {
            plan.nuevas++;
            state.exists = true;
            state.revision = change.revision;
            state.vector = change.version_vector;
            state.known = true;
          } else if (relation === 'dominated') {
            plan.obsoletas++;
          } else {
            addConflict('El identificador ya tiene un historial de borrado o una versión causal incompatible.');
          }
        } else {
          plan.nuevas++;
          state.exists = true;
          state.revision = change.revision;
          state.vector = change.version_vector;
          state.known = true;
        }
      } else if (change.operacion === 'UPDATE' || change.operacion === 'DELETE') {
        if (!state.exists && change.operacion === 'DELETE') {
          if (!change.version_vector || !state.known) {
            addConflict('No existe el registro ni un historial local verificable del borrado.');
          } else {
            const relation = compareVersionVectors(change.version_vector, state.vector);
            if (relation === 'dominates') {
              plan.eliminaciones++;
              state.exists = false;
              state.revision = change.revision;
              state.vector = change.version_vector;
            } else if (relation === 'dominated') {
              plan.obsoletas++;
            } else {
              addConflict('El borrado remoto coincide con una versión local o entra en conflicto con otro borrado.');
            }
          }
        } else if (!state.exists) {
          addConflict('El registro que se quiere actualizar no existe localmente.');
        } else if (!change.version_vector || !state.known) {
          const revisionMismatch = change.revision_base != null && state.revision !== Number(change.revision_base);
          addConflict(
            revisionMismatch
              ? 'La revisión local cambió desde la revisión base del paquete. Además, falta un historial causal verificable.'
              : 'Falta un vector de versiones verificable en el paquete o en el registro local; requiere revisión manual.'
          );
        } else {
          const relation = compareVersionVectors(change.version_vector, state.vector);
          if (relation === 'dominates') {
            if (change.operacion === 'DELETE') {
              plan.eliminaciones++;
              state.exists = false;
            } else {
              plan.actualizables++;
              state.exists = true;
            }
            state.revision = change.revision;
            state.vector = change.version_vector;
          } else if (relation === 'dominated') {
            plan.obsoletas++;
          } else {
            addConflict(
              relation === 'concurrent'
                ? 'Los dispositivos modificaron este registro por separado; deben conservarse ambas versiones para que el administrador resuelva el conflicto.'
                : 'El vector de versiones entrante coincide con el local, pero el identificador del cambio es distinto; requiere revisión.'
            );
          }
        }
      }
    }
    return { ...validated, plan, listo_para_aplicar: plan.conflictos.length === 0, solo_analisis: true, advertencia: 'Análisis previo únicamente. No se aplicaron cambios ni se modificó la base local.' };
  }

  async function readSnapshotForRemoteApply() {
    const out = Object.fromEntries(COLLECTIONS.map(key => [key, []]));
    for (const key of COLLECTIONS) {
      const result = await connection.query('SELECT payload_json FROM ' + TABLES[key].table + ' ORDER BY rowid');
      out[key] = (result.values || []).map(row => JSON.parse(row.payload_json));
    }
    return out;
  }

  async function applySyncPackage(input) {
    const inspection = await inspectSyncPackage(input);
    if (inspection.plan?.paquete_ya_recibido) {
      return { aplicado: false, repetido: true, plan: inspection.plan, mensaje: 'El paquete ya había sido recibido; no se modificó la base.' };
    }
    if (inspection.plan?.conflictos?.length) {
      const pkgWithConflicts = typeof input === 'string' ? JSON.parse(input) : input;
      await connection.beginTransaction();
      try {
        for (const conflict of inspection.plan.conflictos) {
          const existing = await connection.query(
            'SELECT conflict_id FROM conflictos_sync WHERE change_id_entrante = ? LIMIT 1',
            [conflict.change_id]
          );
          if (existing.values?.length) continue;
          const change = (pkgWithConflicts.cambios || []).find(item => item.change_id === conflict.change_id);
          const config = change ? TABLES[change.entidad_tipo] : null;
          let localRecord = null;
          if (change && config) {
            const localResult = await connection.query(
              'SELECT payload_json FROM ' + config.table + ' WHERE id = ? LIMIT 1',
              [change.entidad_id]
            );
            if (localResult.values?.[0]?.payload_json) {
              localRecord = JSON.parse(localResult.values[0].payload_json);
            }
          }
          const conflictId = globalThis.crypto?.randomUUID
            ? globalThis.crypto.randomUUID()
            : 'conflict-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2);
          await run(
            'INSERT INTO conflictos_sync (conflict_id, entidad_tipo, entidad_id, change_id_entrante, motivo, registro_local_json, registro_entrante_json, detectado_at_utc, resuelto_at_utc, resolucion, paquete_id, dispositivo_origen) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?)',
            [
              conflictId, conflict.entidad_tipo, conflict.entidad_id, conflict.change_id,
              conflict.motivo, localRecord == null ? null : JSON.stringify(localRecord),
              change == null ? null : JSON.stringify(change), new Date().toISOString(),
              pkgWithConflicts.package_id, pkgWithConflicts.dispositivo_origen
            ]
          );
        }
        await connection.commitTransaction();
      } catch (error) {
        try { await connection.rollbackTransaction(); } catch (_) {}
        throw error;
      }
      return { aplicado: false, requiere_revision: true, conflictos_guardados: inspection.plan.conflictos.length, plan: inspection.plan, mensaje: 'Los conflictos quedaron guardados para revisión. No se aplicó ningún cambio del paquete.' };
    }

    let pkg = input;
    if (typeof pkg === 'string') pkg = JSON.parse(pkg);
    const changes = pkg.cambios.map(change => ({
      ...change,
      version_vector: change.version_vector == null ? null : normalizeVersionVector(change.version_vector)
    }));
    const alreadyReceived = new Set();
    for (const change of changes) {
      const result = await connection.query('SELECT change_id FROM cambios_recibidos WHERE change_id = ? LIMIT 1', [change.change_id]);
      if (result.values?.length) alreadyReceived.add(change.change_id);
    }

    let refreshedSnapshot = null;
    let appliedChanges = 0;
    let skippedStale = 0;
    await connection.beginTransaction();
    try {
      for (const change of changes) {
        if (alreadyReceived.has(change.change_id)) continue;
        const key = change.entidad_tipo;
        const id = String(change.entidad_id);
        const config = TABLES[key];
        const localResult = await connection.query('SELECT id, revision, payload_json FROM ' + config.table + ' WHERE id = ?', [id]);
        const local = localResult.values?.[0] || null;
        const localVersion = await readEntityVersion(key, id);
        const relation = localVersion.known
          ? compareVersionVectors(change.version_vector, localVersion.vector)
          : (change.operacion === 'INSERT' && !local ? 'dominates' : null);

        if (change.operacion === 'INSERT' || change.operacion === 'UPDATE') {
          if (relation === 'dominated') {
            skippedStale++;
          } else {
            const record = change.payload;
            if (!record || String(record.id) !== id) throw new Error('El contenido del cambio remoto no coincide con su identificador.');
            await upsertRecord(key, record);
            const mergedVector = localVersion.known
              ? mergeVersionVectors(localVersion.vector, change.version_vector)
              : change.version_vector;
            await run(
              'INSERT INTO sync_entity_versions (entidad_tipo, entidad_id, version_vector_json, deleted_at_utc, updated_at_utc) VALUES (?, ?, ?, NULL, ?) ON CONFLICT(entidad_tipo, entidad_id) DO UPDATE SET version_vector_json = excluded.version_vector_json, deleted_at_utc = NULL, updated_at_utc = excluded.updated_at_utc',
              [key, id, JSON.stringify(mergedVector), new Date().toISOString()]
            );
            await persistAppendOnlyEvents(key, record, local ? JSON.parse(local.payload_json) : null);
            appliedChanges++;
          }
        } else if (change.operacion === 'DELETE') {
          if (relation === 'dominated') {
            skippedStale++;
          } else {
            await run('DELETE FROM ' + config.table + ' WHERE id = ?', [id]);
            revisions[key].delete(id);
            const mergedVector = localVersion.known
              ? mergeVersionVectors(localVersion.vector, change.version_vector)
              : change.version_vector;
            await run(
              'INSERT INTO sync_entity_versions (entidad_tipo, entidad_id, version_vector_json, deleted_at_utc, updated_at_utc) VALUES (?, ?, ?, ?, ?) ON CONFLICT(entidad_tipo, entidad_id) DO UPDATE SET version_vector_json = excluded.version_vector_json, deleted_at_utc = excluded.deleted_at_utc, updated_at_utc = excluded.updated_at_utc',
              [key, id, JSON.stringify(mergedVector), change.payload?.deletedAt || change.fecha_utc || new Date().toISOString(), new Date().toISOString()]
            );
            appliedChanges++;
          }
        }

        await run(
          'INSERT INTO cambios_recibidos (change_id, package_id, dispositivo_origen, aplicado_at_utc) VALUES (?, ?, ?, ?)',
          [change.change_id, pkg.package_id, pkg.dispositivo_origen, new Date().toISOString()]
        );
      }

      if (changes.some(change => change.entidad_tipo === 'cuentas' && !alreadyReceived.has(change.change_id))) {
        const paymentSnapshot = await readSnapshotForRemoteApply();
        await rebuildPayments(paymentSnapshot);
      }
      await run(
        'INSERT INTO paquetes_intercambio (package_id, dispositivo_origen, creado_at_utc, version_esquema, tipo, sha256_hex, estado) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(package_id) DO UPDATE SET estado = excluded.estado',
        [pkg.package_id, pkg.dispositivo_origen, pkg.creado_at_utc, 1, 'incremental', pkg.sha256_hex, 'aplicado']
      );
      refreshedSnapshot = await readSnapshotForRemoteApply();
      await connection.commitTransaction();
      lastSnapshot = clone(refreshedSnapshot);
      return {
        aplicado: true,
        paquete_id: pkg.package_id,
        cambios_aplicados: appliedChanges,
        cambios_omitidos: alreadyReceived.size + skippedStale,
        plan: inspection.plan,
        mensaje: 'Paquete aplicado en una transacción. Los cambios remotos no se registraron como cambios locales salientes.'
      };
    } catch (error) {
      try { await connection.rollbackTransaction(); } catch (_) {}
      try {
        for (const key of COLLECTIONS) {
          const rows = await connection.query('SELECT id, revision FROM ' + TABLES[key].table);
          revisions[key] = new Map((rows.values || []).map(row => [String(row.id), Number(row.revision) || 1]));
        }
      } catch (_) {}
      throw error;
    }
  }

  async function prepareSyncPackage() {
    const deviceId = await getDeviceId();
    const pending = await connection.query(
      "SELECT change_id, entidad_tipo, entidad_id, operacion, revision_base, revision, dispositivo_id, fecha_utc, payload_json, version_vector_json FROM cambios_sync WHERE estado = 'pendiente' ORDER BY rowid"
    );
    const rows = pending.values || [];
    const packageId = globalThis.crypto?.randomUUID
      ? globalThis.crypto.randomUUID()
      : 'package-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2);
    const createdAt = new Date().toISOString();
    const changes = rows.map(row => ({
      change_id: String(row.change_id),
      entidad_tipo: String(row.entidad_tipo),
      entidad_id: String(row.entidad_id),
      operacion: String(row.operacion),
      revision_base: row.revision_base == null ? null : Number(row.revision_base),
      revision: Number(row.revision),
      dispositivo_id: String(row.dispositivo_id),
      fecha_utc: String(row.fecha_utc),
      payload: row.payload_json == null ? null : JSON.parse(row.payload_json),
      ...(row.version_vector_json ? { version_vector: normalizeVersionVector(JSON.parse(row.version_vector_json)) } : {})
    }));
    const unsignedPackage = {
      formato: 'SME_SYNC_PACKAGE',
      version_formato: 1,
      package_id: packageId,
      dispositivo_origen: deviceId,
      creado_at_utc: createdAt,
      tipo: 'incremental',
      cambios: changes
    };
    const hash = await sha256Hex(JSON.stringify(unsignedPackage));
    const packageData = { ...unsignedPackage, sha256_hex: hash };
    await connection.beginTransaction();
    try {
      await run(
        'INSERT INTO paquetes_intercambio (package_id, dispositivo_origen, creado_at_utc, version_esquema, tipo, sha256_hex, estado) VALUES (?, ?, ?, ?, ?, ?, ?)',
        [packageId, deviceId, createdAt, 1, 'incremental', hash, 'preparado']
      );
      await connection.commitTransaction();
    } catch (error) {
      try { await connection.rollbackTransaction(); } catch (_) {}
      throw error;
    }
    return packageData;
  }

  async function recordSyncChange({ key, id, operation, baseRevision, revision, deviceId, payload, versionVector }) {
    const changeId = globalThis.crypto?.randomUUID
      ? globalThis.crypto.randomUUID()
      : 'change-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2);
    await run(
      'INSERT INTO cambios_sync (change_id, entidad_tipo, entidad_id, operacion, revision_base, revision, dispositivo_id, fecha_utc, payload_json, estado, version_vector_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
      [
        changeId, key, String(id), operation, baseRevision ?? null, revision,
        deviceId, new Date().toISOString(), payload == null ? null : JSON.stringify(payload), 'pendiente',
        versionVector == null ? null : JSON.stringify(normalizeVersionVector(versionVector))
      ]
    );
  }

  async function upsertRecord(key, record) {
    const config = TABLES[key];
    const explicit = config.fields(record);
    const id = String(record.id);
    const revision = (revisions[key].get(id) || 0) + 1;
    const fields = { id, ...explicit, payload_json: JSON.stringify(record), revision, updated_at_utc: new Date().toISOString() };
    const columns = Object.keys(fields);
    const values = columns.map(name => fields[name]);
    const placeholders = columns.map(() => '?').join(', ');
    const updates = columns.filter(name => name !== 'id').map(name => name + '=excluded.' + name).join(', ');
    await run('INSERT INTO ' + config.table + ' (' + columns.join(', ') + ') VALUES (' + placeholders + ') ON CONFLICT(id) DO UPDATE SET ' + updates, values);
    revisions[key].set(id, revision);
  }

  function historyItems(record) {
    return Array.isArray(record?.historial) ? record.historial : [];
  }

  async function persistAppendOnlyEvents(key, record, previous) {
    const entityTypes = { tareas: 'tarea', avisos: 'aviso', solicitudesGasto: 'gasto' };
    const entityType = entityTypes[key];
    if (!entityType) return;
    const existingEvents = new Set(historyItems(previous).map(item => String(item.id)));
    for (const event of historyItems(record)) {
      const eventId = ref(event?.id);
      if (!eventId || existingEvents.has(eventId)) continue;
      const actor = ref(event.usuarioId) || 'sme-legacy';
      const at = event.fecha || new Date().toISOString();
      const action = String(event.accion || event.tipo || 'actualizacion');
      const before = event.estadoAnterior ?? null;
      const after = event.estadoNuevo ?? record.estado ?? null;
      const reason = event.motivo ?? event.detalle ?? null;
      await run(
        'INSERT OR IGNORE INTO sme_auditoria (id, entidad_tipo, entidad_id, accion, usuario_id, estado_anterior, estado_nuevo, motivo, datos_json, created_at_utc) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        [eventId, entityType, String(record.id), action, actor, before, after, reason, JSON.stringify(event), at]
      );
      if (key === 'tareas') {
        await run(
          'INSERT OR IGNORE INTO sme_tarea_eventos (id, tarea_id, usuario_id, accion, estado_anterior, estado_nuevo, motivo, datos_json, created_at_utc) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
          [eventId, String(record.id), actor, action, before, after, reason, JSON.stringify(event), at]
        );
      }
    }
    if (key === 'avisos') {
      const oldIds = new Set((Array.isArray(previous?.derivaciones) ? previous.derivaciones : []).map(item => String(item.id)));
      for (const step of (Array.isArray(record.derivaciones) ? record.derivaciones : [])) {
        const stepId = ref(step?.id);
        if (!stepId || oldIds.has(stepId)) continue;
        await run(
          'INSERT OR IGNORE INTO sme_aviso_derivaciones (id, aviso_id, origen_usuario_id, destino_usuario_id, destino_equipo_id, motivo_derivacion, accion_solicitada, plazo_utc, estado, comentario_respuesta, created_at_utc, received_at_utc, responded_at_utc) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
          [stepId, String(record.id), ref(step.origenUsuarioId) || 'sme-legacy', ref(step.destinoUsuarioId), ref(step.destinoEquipoId), String(step.motivo || 'Derivación'), step.accionSolicitada ?? null, step.plazo ?? null, step.estado || 'enviado', step.comentarioRespuesta ?? null, step.fecha || new Date().toISOString(), step.recibidoAt ?? null, step.respondidoAt ?? null]
        );
      }
    }
  }

  async function rebuildPayments(snapshot) {
    await run('DELETE FROM pagos_cuenta');
    for (const account of snapshot.cuentas) {
      const payments = Array.isArray(account.pagos) ? account.pagos : [];
      for (let index = 0; index < payments.length; index += 1) {
        const payment = payments[index];
        const paymentKey = payment.id === undefined || payment.id === null ? 'legacy-' + index : String(payment.id);
        const id = String(account.id) + '::' + paymentKey + '::' + index;
        const movement = payment.id === undefined || payment.id === null ? null : snapshot.movimientos.find(item => String(item.cuentaId ?? '') === String(account.id) && String(item.pagoId ?? '') === String(payment.id));
        const fields = [
          id, String(account.id), payment.fecha ?? null, payment.hora ?? null,
          cents(payment.importe), payment.medioPago ?? null, payment.acreditacion ?? null,
          movement ? String(movement.id) : null, JSON.stringify(payment), 1, new Date().toISOString()
        ];
        await run(
          'INSERT INTO pagos_cuenta (id, cuenta_id, fecha, hora, importe_centavos, medio_pago, acreditacion, movimiento_id, payload_json, revision, updated_at_utc) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
          fields
        );
      }
    }
  }

  async function persistSnapshot(snapshot, options = {}) {
    validateSnapshot(snapshot);
    const changes = new Set();
    let auditImported = 0;
    const deviceId = await getDeviceId();

    await connection.beginTransaction();
    try {
      for (const key of COLLECTIONS) {
        const before = new Map((lastSnapshot[key] || []).map(record => [String(record.id), JSON.stringify(record)]));
        const after = new Map(snapshot[key].map(record => [String(record.id), JSON.stringify(record)]));
        const table = TABLES[key].table;

        for (const id of before.keys()) {
          if (!after.has(id)) {
            const previousRecord = (lastSnapshot[key] || []).find(item => String(item.id) === id);
            const baseRevision = revisions[key].get(id) || 1;
            const nextRevision = baseRevision + 1;
            const deletedAt = new Date().toISOString();
            const versionVector = await advanceEntityVersion(key, id, deviceId, deletedAt);
            await recordSyncChange({
              key, id, operation: 'DELETE', baseRevision, revision: nextRevision,
              deviceId, versionVector, payload: previousRecord ? { ...previousRecord, deletedAt } : null
            });
            await run('DELETE FROM ' + table + ' WHERE id = ?', [id]);
            revisions[key].delete(id);
            changes.add(key);
          }
        }

        for (const record of snapshot[key]) {
          const id = String(record.id);
          if (before.get(id) !== after.get(id)) {
            const previous = (lastSnapshot[key] || []).find(item => String(item.id) === id);
            const baseRevision = revisions[key].get(id) || 0;
            await upsertRecord(key, record);
            const nextRevision = revisions[key].get(id) || baseRevision + 1;
            const versionVector = await advanceEntityVersion(key, id, deviceId, null);
            await recordSyncChange({
              key, id, operation: previous ? 'UPDATE' : 'INSERT', baseRevision,
              revision: nextRevision, deviceId, versionVector, payload: record
            });
            await persistAppendOnlyEvents(key, record, previous);
            changes.add(key);
          }
        }
      }
      if (changes.has('cuentas')) await rebuildPayments(snapshot);
      if (changes.size > 0) {
        await run("INSERT OR REPLACE INTO app_metadata(key,value) VALUES ('migration_status','sqlite-active')");
      }
      if (Array.isArray(options.activityEvents) && options.activityEvents.length) {
        auditImported = await insertActivityEvents(options.activityEvents);
      }
      await connection.commitTransaction();
      lastSnapshot = clone(snapshot);
      return { imported: auditImported, checked: Array.isArray(options.activityEvents) ? options.activityEvents.length : 0 };
    } catch (error) {
      try { await connection.rollbackTransaction(); } catch (_) {}
      // Restore revision bookkeeping because SQLite rolled the transaction back.
      try {
        for (const key of COLLECTIONS) {
          const rows = await connection.query('SELECT id, revision FROM ' + TABLES[key].table);
          revisions[key] = new Map((rows.values || []).map(row => [String(row.id), Number(row.revision) || 1]));
        }
      } catch (_) {}
      throw error;
    }
  }

  async function resolveSyncConflict({ conflictId, choice, resolvedByUserId }) {
    if (typeof conflictId !== 'string' || !conflictId.trim()) throw new Error('Se necesita un conflicto válido.');
    if (choice !== 'local' && choice !== 'incoming') throw new Error('La resolución debe elegir la versión local o la entrante.');
    if (typeof resolvedByUserId !== 'string' || !resolvedByUserId.trim()) throw new Error('Se necesita identificar al usuario administrador que resuelve el conflicto.');

    const conflictResult = await connection.query('SELECT * FROM conflictos_sync WHERE conflict_id = ? LIMIT 1', [conflictId]);
    const conflict = conflictResult.values?.[0];
    if (!conflict) throw new Error('El conflicto ya no existe.');
    if (conflict.resuelto_at_utc) return { resuelto: false, repetido: true, mensaje: 'Este conflicto ya fue resuelto.' };

    const key = String(conflict.entidad_tipo);
    const id = String(conflict.entidad_id);
    const config = TABLES[key];
    if (!config) throw new Error('El tipo de registro del conflicto no es compatible.');
    const incoming = conflict.registro_entrante_json ? JSON.parse(conflict.registro_entrante_json) : null;
    if (!incoming || incoming.change_id !== conflict.change_id_entrante || String(incoming.entidad_id) !== id || !incoming.version_vector) {
      throw new Error('La versión entrante guardada no es válida o no tiene vector causal verificable.');
    }
    const incomingVector = normalizeVersionVector(incoming.version_vector);

    await connection.beginTransaction();
    try {
      const currentResult = await connection.query('SELECT id, revision, payload_json FROM ' + config.table + ' WHERE id = ? LIMIT 1', [id]);
      const currentRow = currentResult.values?.[0] || null;
      const currentRecord = currentRow ? JSON.parse(currentRow.payload_json) : null;
      // Usar siempre el registro local actual: otro conflicto de la misma entidad
      // puede haberse resuelto antes. La relación causal vigente valida si aún
      // corresponde resolver esta versión entrante.
      const savedLocal = conflict.registro_local_json ? JSON.parse(conflict.registro_local_json) : null;
      const localVersion = await readEntityVersion(key, id);
      if (!localVersion.known || compareVersionVectors(localVersion.vector, incomingVector) !== 'concurrent') {
        throw new Error('La relación causal cambió o no puede verificarse. Se necesita volver a analizar el paquete.');
      }

      const selectedRecord = choice === 'local' ? currentRecord : (incoming.operacion === 'DELETE' ? null : incoming.payload);
      if (selectedRecord && String(selectedRecord.id) !== id) throw new Error('El registro entrante no coincide con el identificador.');
      const deviceId = await getDeviceId();
      const resolvedVector = incrementVersionVector(mergeVersionVectors(localVersion.vector, incomingVector), deviceId);
      const now = new Date().toISOString();
      const baseRevision = Number(currentRow?.revision || 0);
      let revision = baseRevision + 1;
      let operation;

      if (selectedRecord) {
        await upsertRecord(key, selectedRecord);
        revision = revisions[key].get(id) || revision;
        await run('INSERT INTO sync_entity_versions (entidad_tipo, entidad_id, version_vector_json, deleted_at_utc, updated_at_utc) VALUES (?, ?, ?, NULL, ?) ON CONFLICT(entidad_tipo, entidad_id) DO UPDATE SET version_vector_json = excluded.version_vector_json, deleted_at_utc = NULL, updated_at_utc = excluded.updated_at_utc', [key, id, JSON.stringify(resolvedVector), now]);
        await persistAppendOnlyEvents(key, selectedRecord, currentRecord);
        operation = currentRecord ? 'UPDATE' : 'INSERT';
      } else {
        await run('DELETE FROM ' + config.table + ' WHERE id = ?', [id]);
        revisions[key].delete(id);
        await run('INSERT INTO sync_entity_versions (entidad_tipo, entidad_id, version_vector_json, deleted_at_utc, updated_at_utc) VALUES (?, ?, ?, ?, ?) ON CONFLICT(entidad_tipo, entidad_id) DO UPDATE SET version_vector_json = excluded.version_vector_json, deleted_at_utc = excluded.deleted_at_utc, updated_at_utc = excluded.updated_at_utc', [key, id, JSON.stringify(resolvedVector), now, now]);
        operation = 'DELETE';
      }

      await recordSyncChange({ key, id, operation, baseRevision, revision, deviceId, versionVector: resolvedVector, payload: selectedRecord || { ...(currentRecord || savedLocal || incoming.payload || {}), deletedAt: now } });
      await run('INSERT OR IGNORE INTO cambios_recibidos (change_id, package_id, dispositivo_origen, aplicado_at_utc) VALUES (?, ?, ?, ?)', [incoming.change_id, conflict.paquete_id || 'resolved-' + conflict.conflict_id, conflict.dispositivo_origen || incoming.dispositivo_id || 'unknown', now]);
      await run('UPDATE conflictos_sync SET resuelto_at_utc = ?, resolucion = ? WHERE conflict_id = ? AND resuelto_at_utc IS NULL', [now, JSON.stringify({ eleccion: choice, usuario_id: resolvedByUserId.trim(), resuelto_at_utc: now, version_vector: resolvedVector }), conflictId]);

      if (key === 'cuentas') await rebuildPayments(await readSnapshotForRemoteApply());
      const refreshedSnapshot = await readSnapshotForRemoteApply();
      await connection.commitTransaction();
      lastSnapshot = clone(refreshedSnapshot);
      return { resuelto: true, conflict_id: conflictId, eleccion: choice, version_vector: resolvedVector, mensaje: 'Conflicto resuelto y decisión registrada como un nuevo cambio causal saliente.' };
    } catch (error) {
      try { await connection.rollbackTransaction(); } catch (_) {}
      try {
        for (const collection of COLLECTIONS) {
          const rows = await connection.query('SELECT id, revision FROM ' + TABLES[collection].table);
          revisions[collection] = new Map((rows.values || []).map(row => [String(row.id), Number(row.revision) || 1]));
        }
      } catch (_) {}
      throw error;
    }
  }

  return {
    isNative: true,
    async load(emptyDB) {
      const snapshot = await readSnapshot(emptyDB);
      const count = COLLECTIONS.reduce((sum, key) => sum + snapshot[key].length, 0);
      if (count === 0) {
        // Si una futura versión contiene datos heredados en localStorage de esta misma APK,
        // migrarlos una sola vez y mantener el origen como copia de seguridad.
        const marker = await connection.query("SELECT value FROM app_metadata WHERE key = 'legacy_localstorage_checked'");
        if (!marker.values?.length) {
          let legacy = null;
          try {
            const raw = localStorage.getItem(storageKey);
            if (raw) legacy = normalizeSnapshot(JSON.parse(raw), emptyDB);
          } catch (_) {}
          if (legacy && COLLECTIONS.some(key => legacy[key].length > 0)) {
            validateSnapshot(legacy);
            await persistSnapshot(legacy);
            await connection.run("INSERT OR REPLACE INTO app_metadata(key,value) VALUES ('legacy_localstorage_checked','migrated')");
            return clone(legacy);
          }
          await connection.run("INSERT OR REPLACE INTO app_metadata(key,value) VALUES ('legacy_localstorage_checked','checked-empty')");
        }
      }
      return snapshot;
    },
    async validateSyncPackage(input) {
      return validateSyncPackage(input);
    },
    async inspectSyncPackage(input) {
      return inspectSyncPackage(input);
    },
    async applySyncPackage(input) {
      const operation = saveQueue.then(() => applySyncPackage(input));
      saveQueue = operation.catch(() => {});
      return operation;
    },
    async resolveSyncConflict(input) {
      const operation = saveQueue.then(() => resolveSyncConflict(input));
      saveQueue = operation.catch(() => {});
      return operation;
    },
    async listSyncConflicts() {
      await saveQueue;
      const result = await connection.query(
        'SELECT conflict_id, entidad_tipo, entidad_id, change_id_entrante, motivo, registro_local_json, registro_entrante_json, detectado_at_utc, paquete_id, dispositivo_origen FROM conflictos_sync WHERE resuelto_at_utc IS NULL ORDER BY detectado_at_utc, conflict_id'
      );
      return (result.values || []).map(row => ({
        ...row,
        registro_local: row.registro_local_json ? JSON.parse(row.registro_local_json) : null,
        registro_entrante: row.registro_entrante_json ? JSON.parse(row.registro_entrante_json) : null
      }));
    },
    async prepareSyncPackage() {
      await saveQueue;
      return prepareSyncPackage();
    },
    async importLegacyActivityEvents(events = []) {
      return importLegacyActivityEvents(events);
    },
    async appendActivityEvent(event) {
      return appendActivityEvent(event);
    },
    async listActivityEvents() {
      return listActivityEvents();
    },
    async save(snapshot) {
      const captured = normalizeSnapshot(clone(snapshot), () => Object.fromEntries(COLLECTIONS.map(k => [k, []])));
      const operation = saveQueue.then(() => persistSnapshot(captured));
      saveQueue = operation.catch(() => {});
      return operation;
    },
    async saveWithActivityEvents(snapshot, events = []) {
      const captured = normalizeSnapshot(clone(snapshot), () => Object.fromEntries(COLLECTIONS.map(k => [k, []])));
      const safeEvents = Array.isArray(events) ? events : [];
      const operation = saveQueue.then(() => persistSnapshot(captured, { activityEvents: safeEvents }));
      saveQueue = operation.catch(() => {});
      return operation;
    },
    async close() {
      await saveQueue;
      await sqlite.closeConnection(DATABASE_NAME, false);
    }
  };
}
