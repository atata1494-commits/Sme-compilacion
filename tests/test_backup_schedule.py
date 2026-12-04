"""Regresiones mínimas para la política de respaldos automáticos de SME.

Estas pruebas inspeccionan los puntos de integración del código fuente; no
sustituyen las pruebas en Android ni verifican el funcionamiento real del SO.
"""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "index.html"
MODULE = (ROOT / "src" / "budget" / "budget-module.js").read_text(encoding="utf-8")
SOURCE = HTML.read_text(encoding="utf-8") + "\n" + MODULE


class BackupScheduleSourceTests(unittest.TestCase):
    def test_daily_and_monthly_names_are_date_scoped(self):
        self.assertIn("SME_BACKUP_DAILY_PREFIX='SME-automatico-diario-'", SOURCE)
        self.assertIn("SME_BACKUP_MONTHLY_PREFIX='SME-historico-mensual-'", SOURCE)
        self.assertIn("smeBackupDateKey(now)", SOURCE)
        self.assertIn("smeBackupMonthKey(now)", SOURCE)

    def test_retention_policy_matches_requirements(self):
        self.assertIn("SME_BACKUP_RETENTION_DAYS=7", SOURCE)
        self.assertIn("SME_BACKUP_RETENTION_MONTHS=60", SOURCE)
        self.assertIn("smePruneAutomaticBackups(SME_BACKUP_DAILY_PREFIX,SME_BACKUP_RETENTION_DAYS)", SOURCE)
        self.assertIn("smePruneAutomaticBackups(SME_BACKUP_MONTHLY_PREFIX,SME_BACKUP_RETENTION_MONTHS)", SOURCE)

    def test_automatic_backup_runs_only_after_native_storage_is_ready(self):
        self.assertIn("db=await storage.load(emptyDB);", SOURCE)
        self.assertIn("if(storage?.isNative){void smeRunAutomaticBackups()}", SOURCE)
        self.assertIn("const serialized=smeValidateBackupSnapshot(smeCreatePortableBackup());", SOURCE)

    def test_backup_is_read_back_and_parsed_after_write(self):
        self.assertIn("await Filesystem.writeFile({path:name,data:serialized,directory:Directory.Documents,encoding:Encoding.UTF8})", SOURCE)
        self.assertIn("await Filesystem.readFile({path:name,directory:Directory.Documents,encoding:Encoding.UTF8})", SOURCE)
        self.assertIn("JSON.parse(typeof readback.data==='string'?readback.data:'')", SOURCE)

    def test_backup_validation_rejects_missing_and_duplicate_ids(self):
        self.assertIn("throw new Error('Registro sin identificador en '+key+'.')", SOURCE)
        self.assertIn("throw new Error('Identificador duplicado '+id+' en '+key+'.')", SOURCE)

    def test_manual_backup_preserves_single_owner_for_reinstallation(self):
        self.assertIn("function smeCreatePortableBackup()", SOURCE)
        self.assertIn("_smeBackupMetadata:{appId:'servicios-mecanicos-enzo',formatVersion:3", SOURCE)
        self.assertIn("ownerId:isOwner?String(owner.id):'',users", SOURCE)
        self.assertIn("smeRecoverOwnerButton", SOURCE)
        self.assertIn("smeStartOwnerSetupButton", SOURCE)
        self.assertIn("Confirmás que esta es la primera instalación", SOURCE)
        self.assertIn('style="display:none"', SOURCE)
        self.assertIn("metadata.ownerId||(Array.isArray(metadata.users)&&metadata.users.length)", SOURCE)
        self.assertIn("Cuenta propietaria recuperada desde el respaldo", SOURCE)
        self.assertIn("debe contener una única cuenta dueña", SOURCE)
        self.assertIn("String(u.id)===String(metadata.ownerId)&&u.isPrimary===true", SOURCE)
        self.assertIn("users.filter(u=>u.isPrimary===true).length!==1", SOURCE)

    def test_secondary_account_is_never_promoted_to_owner_by_position(self):
        start = SOURCE.index("function smeOwnerAccount()")
        end = SOURCE.index("function smeCanBackup(", start)
        owner_resolver = SOURCE[start:end]
        self.assertNotIn("||smeUsers[0]||null", owner_resolver)
        self.assertIn("No se modificó nada", SOURCE)

    def test_android_file_picker_does_not_lock_session_during_restore(self):
        self.assertIn("smeBeginFilePicker();fileInput.click()", SOURCE)
        self.assertIn("if(smeFilePickerPending)return;", SOURCE)
        self.assertIn("smeFinishFilePicker();if(!smeCanBackup('edit'))", SOURCE)
        self.assertIn("if(!smeAuthenticated||smeFilePickerPending)return;", SOURCE)
        self.assertIn("if(document.visibilityState==='visible'&&smeAuthenticated&&smeFilePickerPending)", SOURCE)

    def test_full_sqlite_restore_is_native_validated_and_reversible(self):
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        storage = (ROOT / "src/storage/sqlite-store.js").read_text(encoding="utf-8")
        configure = (ROOT / "scripts/configure-android-backups.mjs").read_text(encoding="utf-8")
        self.assertIn("pickAndValidateRestore", plugin)
        self.assertIn("PRAGMA integrity_check", plugin)
        self.assertIn("REQUIRED_TABLES", plugin)
        self.assertIn("PRAGMA user_version", plugin)
        self.assertIn("sha256(bytes)", plugin)
        self.assertIn("SME-pre-restauracion-", plugin)
        self.assertIn("validateDatabase(safety)", plugin)
        self.assertIn("safety.length() != database.length()", plugin)
        self.assertIn("renameTo(database)", plugin)
        self.assertIn("registerPlugin(SmeBackupPlugin.class)", configure)
        self.assertIn("SmeBackupPlugin.java.template", configure)
        self.assertIn("async close()", storage)
        self.assertIn("Restaurar copia completa (.db)", SOURCE)
        self.assertIn("smeStyledConfirm('Confirmar restauración completa'", SOURCE)
        self.assertIn("SmeBackup.commitRestore", SOURCE)
        self.assertIn("checkpointDatabase(database)", plugin)
        self.assertIn("PRAGMA wal_checkpoint(TRUNCATE)", plugin)
        self.assertIn('new File(database.getAbsolutePath() + "-wal")', plugin)
        self.assertIn('new File(database.getAbsolutePath() + "-shm")', plugin)

    def test_sqlite_restore_requires_primary_password_and_reports_outcome(self):
        self.assertIn("smeCurrentUser.isPrimary!==true", SOURCE)
        self.assertIn("smeAskPassword('Autorizar restauración'", SOURCE)
        self.assertIn("smeHashPassword(enteredPassword,smeCurrentUser.salt)", SOURCE)
        self.assertIn("RESULTADO: RESTAURACIÓN COMPLETADA", SOURCE)
        self.assertIn("RESULTADO: RESTAURACIÓN NO COMPLETADA", SOURCE)
        self.assertIn("await smeShowMessage('Informe de restauración',report,'success')", SOURCE)
        self.assertIn("await smeShowMessage('Informe de restauración',report,'error')", SOURCE)
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        self.assertIn('response.put("clientCount", finalStats.getInt("clientCount"))', plugin)

    def test_startup_snapshot_is_supplemented_by_native_background_worker(self):
        # JavaScript startup snapshots alone do not run with the app closed.
        self.assertIn("no sustituye un trabajador nativo Android", SOURCE)
        self.assertIn("if(storage?.isNative){void smeRunAutomaticBackups()}", SOURCE)
        workflow = (ROOT / ".github/workflows/build-android-apk.yml").read_text(encoding="utf-8")
        self.assertIn("node scripts/configure-android-backups.mjs", workflow)
        worker = (ROOT / "scripts/templates/SmeBackupWorker.java.template").read_text(encoding="utf-8")
        self.assertIn("VACUUM INTO", worker)
        self.assertIn("PRAGMA integrity_check", worker)
        self.assertIn("SME-auto-diario-", worker)
        self.assertIn("SME-historico-mensual-", worker)


    def test_manual_full_sqlite_export_is_separate_from_portable_json(self):
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        self.assertIn("function smeBackupPage()", SOURCE)
        self.assertIn("data-page=\"mas\"", SOURCE)
        self.assertIn("else if(page==='respaldos')smeBackupPage()", SOURCE)
        self.assertIn("data-backup-panel", SOURCE)
        self.assertIn("Copia completa del dispositivo · SQLite", SOURCE)
        self.assertIn("Copias automáticas locales", SOURCE)
        self.assertIn("saveFullDatabaseBackup", plugin)
        self.assertIn("ACTION_CREATE_DOCUMENT", plugin)
        self.assertIn("checkpointDatabase(database)", plugin)
        self.assertIn("validateDatabase(database)", plugin)
        self.assertIn("SME-copia-completa.db", plugin)
        self.assertIn("id=\"backupFullDatabaseBtn\"", SOURCE)
        self.assertIn("SmeBackup.saveFullDatabaseBackup", SOURCE)
        self.assertIn("Exportar respaldo JSON", SOURCE)
        self.assertIn("Restaurar copia completa (.db)", SOURCE)

    def test_orientative_budget_is_optional_and_kept_distinct_from_formal_quote(self):
        # La consulta rápida ahora vive en el módulo independiente, no en el HTML monolítico.
        self.assertIn('id="sme-budget-quick-form"', MODULE)
        self.assertIn('name="quickPrice"', MODULE)
        self.assertIn('name="usePriceRange"', MODULE)
        self.assertIn("tipo:'Orientativo'", MODULE)
        self.assertIn("estimacionMinima:String(low)", MODULE)
        self.assertIn("estimacionMaxima:String(requestedRange?high:low)", MODULE)
        self.assertIn("requestedRange&&(high<low||high<=0)", MODULE)
        self.assertIn("usarRangoPrecio:!!requestedRange", MODULE)
        self.assertIn("No se realizarán trabajos adicionales sin autorización", MODULE)
        self.assertIn("ctx.share(quoteTitle(q),quoteText(q))", MODULE)
        self.assertIn("Es una referencia inicial, no un presupuesto definitivo", MODULE)




    def test_budget_module_separates_private_costs_and_permissions(self):
        # Las pestañas se generan desde permisos y los datos internos quedan en el módulo.
        self.assertIn("const allowedTabs=[];", MODULE)
        self.assertIn("allowedTabs.push(['quick','Consulta rápida'],['formal','Presupuesto formal']);", MODULE)
        self.assertIn("allowedTabs.push(['costs','Costos internos']);", MODULE)
        self.assertIn("allowedTabs.push(['records','Historial']);", MODULE)
        for pane in ("quick", "formal", "costs", "records"):
            self.assertIn('data-budget-pane="' + pane + '"', MODULE)
        self.assertIn('id="smeInternalCostForm"', MODULE)
        self.assertIn("const canReadCosts = can('presupuestos', 'costs');", MODULE)
        self.assertIn("const canEditCosts = can('presupuestos', 'costs-edit');", MODULE)
        for field in ("hours", "hourlyCost", "partsCost", "externalCost", "consumablesCost",
                      "shippingCost", "overheadCost", "paymentFeePct", "paymentFeeFixed",
                      "taxRatePct", "targetMarginPct"):
            self.assertIn(field, MODULE)
        self.assertIn("q.analisisInterno=Object.fromEntries", MODULE)
        self.assertIn("if(!canEditCosts)return;", MODULE)
        self.assertIn("if(!canReadCosts)return;", MODULE)
        start = MODULE.index("const customerDocument = q =>")
        end = MODULE.index("const buildDocumentHtml = q =>", start)
        customer_document = MODULE[start:end]
        for field in ("hourlyCost", "partsCost", "targetMarginPct", "paymentFeePct", "analisisInterno"):
            self.assertNotIn(field, customer_document)


    def test_faatra_hourly_reference_is_permission_gated_and_never_sets_shop_prices(self):
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        self.assertIn("function smeCanSeeFaatraReference()", SOURCE)
        self.assertIn("if(!smeAuthenticated||!smeCurrentUser)return false;", SOURCE)
        self.assertIn("if(!force&&state.lastAttemptDate===today&&!state.lastError)", SOURCE)
        self.assertIn("smeFaatraReferenceCardMarkup()", SOURCE)
        self.assertIn("else if(page==='gestion')smeRenderHubPage('Gestión'", SOURCE)
        self.assertIn("if(open){", SOURCE)
        self.assertIn("smeNavigateTo('gestion')", SOURCE)
        self.assertIn("permissions.horaTallerFaatra", SOURCE)
        self.assertIn("permissions.horaTallerFaatra=isPrimary?'view'", SOURCE)
        self.assertIn("smeFaatraPermissionOptions", SOURCE)
        self.assertIn("smeCheckFaatraReference(force=false)", SOURCE)
        self.assertIn("lastAttemptDate", SOURCE)
        self.assertIn("FAATRA todavía no muestra un período posterior", SOURCE)
        self.assertIn("El precio del taller lo decide únicamente la persona autorizada", SOURCE)
        self.assertIn("fetchFaatraHourlyReference", plugin)
        self.assertIn("https://www.faatra.org.ar/servicios/costo-hora/", plugin)
        self.assertIn("No se modificó ningún precio de SME", plugin)
        self.assertNotIn("hourlyCost.value=result.value", SOURCE)
        self.assertNotIn("quote.importe=result.value", SOURCE)


    def test_sqlite_backups_validate_parts_orders_table_and_json(self):
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        worker = (ROOT / "scripts/templates/SmeBackupWorker.java.template").read_text(encoding="utf-8")
        self.assertIn('"sme_pedidos_repuestos"', plugin)
        self.assertIn('"sme_solicitudes_gasto", "sme_pedidos_repuestos"', plugin)
        self.assertIn('"sme_solicitudes_gasto", "sme_pedidos_repuestos"', worker)

    def test_background_worker_validates_json_rows_and_attachment_hashes(self):
        worker = (ROOT / "scripts/templates/SmeBackupWorker.java.template").read_text(encoding="utf-8")
        self.assertIn('String[] jsonTables = new String[]', worker)
        self.assertIn('"sme_pedidos_repuestos"', worker)
        self.assertIn('new JSONTokener(payload).nextValue()', worker)
        self.assertIn('SELECT datos, sha256_hex FROM adjuntos', worker)
        self.assertIn('MessageDigest.getInstance("SHA-256")', worker)
        self.assertIn('if (!sha256(bytes).equalsIgnoreCase(expected))', worker)
        self.assertIn('private void validateSnapshot(File file) throws Exception', worker)

    def test_background_worker_requires_same_full_table_set_as_manual_validator(self):
        worker = (ROOT / "scripts/templates/SmeBackupWorker.java.template").read_text(encoding="utf-8")
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        for table in ["schema_migrations", "app_metadata", "presupuestos", "sme_tarea_dependencias", "sme_permisos_usuario"]:
            self.assertIn(table, worker)
            self.assertIn(table, plugin)

    def test_backup_worker_closes_required_tables_cursor_before_json_validation(self):
        worker = (ROOT / "scripts/templates/SmeBackupWorker.java.template").read_text(encoding="utf-8")
        self.assertIn('if (!names.contains(required)) throw new IllegalStateException("Falta la tabla requerida en el respaldo: " + required);\n                }\n            }\n            String[] jsonTables', worker)


    def test_native_worker_uses_the_same_sqlite_filename_as_restore_plugin(self):
        worker = (ROOT / "scripts/templates/SmeBackupWorker.java.template").read_text(encoding="utf-8")
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        storage = (ROOT / "src/storage/sqlite-store.js").read_text(encoding="utf-8")
        database_name = "sme_tallerSQLite.db"
        self.assertIn('getDatabasePath("' + database_name + '")', worker)
        self.assertIn('DATABASE_FILE = "' + database_name + '"', plugin)
        self.assertIn("const DATABASE_NAME = 'sme_taller';", storage)
        self.assertIn(database_name, worker)
        self.assertIn(database_name, plugin)

    def test_native_worker_and_manual_restore_validate_same_required_tables(self):
        worker = (ROOT / "scripts/templates/SmeBackupWorker.java.template").read_text(encoding="utf-8")
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        required = ["schema_migrations", "app_metadata", "clientes", "vehiculos", "trabajos",
                    "presupuestos", "movimientos", "eventos", "recepciones", "diagnosticos",
                    "cuentas", "pagos_cuenta", "adjuntos", "cambios_sync", "cambios_recibidos",
                    "paquetes_intercambio", "conflictos_sync", "asistencias", "terceros",
                    "trabajos_externos", "config_horarios", "sme_tareas", "sme_avisos",
                    "sme_solicitudes_gasto", "sme_pedidos_repuestos", "sme_auditoria",
                    "sme_tarea_eventos", "sme_aviso_derivaciones", "sme_tarea_dependencias",
                    "sme_permisos_usuario"]
        for table in required:
            with self.subTest(table=table):
                self.assertIn('"' + table + '"', worker)
                self.assertIn('"' + table + '"', plugin)


    def test_restore_safety_copy_is_verified_byte_for_byte_with_sha256(self):
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        self.assertIn("sha256File(safety).equals(sha256File(database))", plugin)
        self.assertIn("private static String sha256File(File file)", plugin)
        self.assertIn("digest.update(buffer, 0, count)", plugin)

    def test_restore_safety_copy_retention_keeps_five_and_runs_only_after_success(self):
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        self.assertIn("pruneSafetyCopies(safety.getParentFile(), safety, 5)", plugin)
        self.assertIn('name.startsWith("SME-pre-restauracion-")', plugin)
        self.assertIn('name.endsWith(".db")', plugin)
        self.assertIn("Long.compare(right.lastModified(), left.lastModified())", plugin)
        self.assertLess(plugin.index("finalStats = validateDatabase(database)"),
                        plugin.index("pruneSafetyCopies(safety.getParentFile(), safety, 5)"))
        self.assertIn("i = keep - 1", plugin)

    def test_interrupted_restore_recovery_runs_before_sqlite_open(self):
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        self.assertIn("public void recoverInterruptedRestore(PluginCall call)", plugin)
        self.assertIn('DATABASE_FILE + ".pre-restore"', plugin)
        self.assertIn("validateDatabase(previous)", plugin)
        self.assertIn("previous.renameTo(database)", plugin)
        startup = SOURCE.index("await SmeBackup.recoverInterruptedRestore();")
        open_storage = SOURCE.index("storage=await openSMEStorage(KEY);")
        self.assertLess(startup, open_storage)

    def test_interrupted_restore_cleans_orphaned_staging_file_only_after_database_is_safe(self):
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        self.assertIn('DATABASE_FILE + ".restore"', plugin)
        self.assertIn("deleteOrphanIncoming(incoming)", plugin)
        self.assertIn("private static void deleteOrphanIncoming(File incoming)", plugin)
        self.assertIn("if (database.isFile()) {\n                    validateDatabase(database);\n                    deleteOrphanIncoming(incoming);", plugin)
        self.assertIn("JSObject stats = validateDatabase(database);\n            deleteOrphanIncoming(incoming);", plugin)

    def test_interrupted_restore_recovery_does_not_replace_a_valid_new_database(self):
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        self.assertIn("if (currentValid)", plugin)
        self.assertIn('"new_database_valid_previous_retained"', plugin)
        self.assertIn('"previous_database_restored"', plugin)
        recovery_start = plugin.index("public void recoverInterruptedRestore(PluginCall call)")
        recovery_end = plugin.index("@PluginMethod", recovery_start + 20)
        recovery = plugin[recovery_start:recovery_end]
        valid_branch_start = recovery.index("if (currentValid)")
        valid_branch_end = recovery.index("validateDatabase(previous)", valid_branch_start)
        valid_branch = recovery[valid_branch_start:valid_branch_end]
        self.assertIn("previousDatabaseRetained", valid_branch)
        self.assertNotIn("previous.delete()", valid_branch)
        self.assertIn("SME detectó una restauración interrumpida", plugin)

    def test_interrupted_restore_removes_invalid_database_wal_sidecars_before_recovery(self):
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        start = plugin.index("public void recoverInterruptedRestore(PluginCall call)")
        end = plugin.index("@PluginMethod", start + 20)
        recovery = plugin[start:end]
        validate_previous = recovery.index("validateDatabase(previous)")
        delete_wal = recovery.index('deleteSidecar(new File(database.getAbsolutePath() + "-wal"))')
        delete_shm = recovery.index('deleteSidecar(new File(database.getAbsolutePath() + "-shm"))')
        delete_database = recovery.index("if (database.exists() && !database.delete())")
        self.assertLess(validate_previous, delete_wal)
        self.assertLess(delete_wal, delete_shm)
        self.assertLess(delete_shm, delete_database)
        self.assertIn("sidecars", recovery)

    def test_restore_safety_copy_names_are_collision_resistant(self):
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        self.assertIn('new SimpleDateFormat("yyyyMMdd-HHmmss-SSS", Locale.ROOT)', plugin)
        self.assertIn('UUID.randomUUID().toString().substring(0, 8)', plugin)
        self.assertIn('SME-pre-restauracion-', plugin)


    def test_restore_closes_sqlite_before_swap_and_reloads_afterward(self):
        close_at = SOURCE.index("await storage.close();", SOURCE.index("const restoreResult=await SmeBackup.commitRestore") - 1200)
        commit_at = SOURCE.index("SmeBackup.commitRestore({token:selected.token})")
        success_reload_at = SOURCE.index("location.reload();", commit_at)
        failure_reload_at = SOURCE.index("if(storageClosed)location.reload();", commit_at)
        self.assertLess(close_at, commit_at)
        self.assertLess(commit_at, success_reload_at)
        self.assertLess(success_reload_at, failure_reload_at)
        self.assertIn("let selected=null,storageClosed=false;", SOURCE)
        self.assertIn("if(storageClosed)location.reload();", SOURCE)


    def test_manual_restore_retention_is_isolated_from_automatic_daily_and_monthly_backups(self):
        plugin = (ROOT / "scripts/templates/SmeBackupPlugin.java.template").read_text(encoding="utf-8")
        worker = (ROOT / "scripts/templates/SmeBackupWorker.java.template").read_text(encoding="utf-8")
        restore_start = plugin.index("public void commitRestore(PluginCall call)")
        restore_end = plugin.index("private File stagedFile(String token)", restore_start)
        restore = plugin[restore_start:restore_end]
        safety_start = plugin.index("private static void pruneSafetyCopies(")
        safety_end = plugin.index("private static String sha256File(", safety_start)
        safety_prune = plugin[safety_start:safety_end]

        # La restauración manual solo administra la base SQLite y sus copias internas;
        # no debe borrar ni podar los archivos publicados en Documents/SME/Respaldos.
        self.assertIn('"SME/restore-safety"', restore)
        self.assertNotIn("RELATIVE_FOLDER", restore)
        self.assertNotIn("DAILY_PREFIX", restore)
        self.assertNotIn("MONTHLY_PREFIX", restore)
        self.assertNotIn("MediaStore", restore)
        self.assertIn('name.startsWith("SME-pre-restauracion-")', safety_prune)
        self.assertIn('name.endsWith(".db")', safety_prune)
        self.assertIn('"SME-auto-diario-"', worker)
        self.assertIn('"SME-historico-mensual-"', worker)
        self.assertIn("prune(DAILY_PREFIX, 7)", worker)
        self.assertIn("prune(MONTHLY_PREFIX, 60)", worker)

    def test_native_backup_publication_is_verified_before_becoming_visible(self):
        worker = (ROOT / "scripts/templates/SmeBackupWorker.java.template").read_text(encoding="utf-8")
        self.assertIn("final String expectedHash = sha256File(snapshot);", worker)
        self.assertIn("resolver.openInputStream(destination)", worker)
        self.assertIn("expectedHash.equals(sha256Stream(verification))", worker)
        self.assertIn("ready.put(MediaStore.MediaColumns.IS_PENDING, 0);", worker)
        self.assertLess(worker.index("expectedHash.equals(sha256Stream(verification))"),
                        worker.index("ready.put(MediaStore.MediaColumns.IS_PENDING, 0);"))
        self.assertIn("if (!completed) resolver.delete(destination, null, null);", worker)

    def test_legacy_android_backup_uses_verified_staging_file_and_atomic_rename(self):
        worker = (ROOT / "scripts/templates/SmeBackupWorker.java.template").read_text(encoding="utf-8")
        self.assertIn('name + ".tmp-" + UUID.randomUUID()', worker)
        self.assertIn("output.getFD().sync();", worker)
        self.assertIn("staging.length() != snapshot.length()", worker)
        self.assertIn("expectedHash.equals(sha256File(staging))", worker)
        self.assertIn("!staging.renameTo(destination)", worker)
        self.assertIn("if (staging.exists() && !staging.delete())", worker)


if __name__ == "__main__":
    unittest.main(verbosity=2)
