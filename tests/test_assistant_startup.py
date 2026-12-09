"""Regresión del arranque: preparar el modelo una vez y no repetir el splash."""
from pathlib import Path
import unittest

SOURCE = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
PLUGIN_SOURCE = (Path(__file__).resolve().parents[1] / "scripts/templates/SmeLocalModelPlugin.java.template").read_text(encoding="utf-8")
STARTUP = SOURCE.split("async function smePrepareLocalAssistantAtStartup()", 1)[1].split(
    "void smePrepareLocalAssistantAtStartup();", 1
)[0]


class AssistantStartupTests(unittest.TestCase):
    def test_first_install_screen_uses_the_workshop_logo_not_text_emblem(self):
        self.assertIn('<img class="sme-startup-logo" src="./logo.svg" alt="Servicios Mecánicos Enzo">', SOURCE)
        self.assertNotIn('class="sme-startup-emblem"', SOURCE)
        self.assertIn(".sme-startup-logo{", SOURCE)
        self.assertTrue((Path(__file__).resolve().parents[1] / "logo.svg").is_file())

    def test_existing_verified_model_skips_setup_screen(self):
        self.assertIn('id="smeStartupScreen" hidden', SOURCE)
        status_check = STARTUP.index("const current=await SmeLocalModel.status()")
        installed_branch = STARTUP.index("if(current&&current.installed)")
        show_screen = STARTUP.index("if(screen)screen.hidden=false")
        self.assertLess(status_check, installed_branch)
        self.assertLess(installed_branch, show_screen)
        branch = STARTUP[installed_branch:show_screen]
        self.assertIn("finish()", branch)
        self.assertIn("void SmeLocalModel.load().catch", branch)
        self.assertNotIn("await SmeLocalModel.load()", branch)

    def test_first_install_starts_download_without_blocking_entry_to_sme(self):
        self.assertIn("await SmeLocalModel.ensureModel()", STARTUP)
        self.assertIn("podés entrar a SME sin esperar", STARTUP)
        self.assertIn("proceed.onclick=finish", STARTUP)
        self.assertIn("setInterval(()=>{void updateDownloadStatus()},1500)", STARTUP)
        self.assertIn("await SmeLocalModel.load()", STARTUP)
        self.assertIn("sme_local_assistant_setup_seen_v1", STARTUP)

    def test_android_download_manager_continues_without_waiting_in_plugin_call(self):
        self.assertIn("DownloadManager manager", PLUGIN_SOURCE)
        self.assertIn("manager.enqueue(request)", PLUGIN_SOURCE)
        self.assertIn("call.resolve(started)", PLUGIN_SOURCE)
        self.assertIn("private JSObject inspectDownloadState()", PLUGIN_SOURCE)
        self.assertIn("DownloadManager.STATUS_SUCCESSFUL", PLUGIN_SOURCE)
        self.assertIn("MODEL_SHA256.equals(sha256(temporary))", PLUGIN_SOURCE)
        self.assertNotIn("while (!completed)", PLUGIN_SOURCE)
        self.assertNotIn("Thread.sleep(900)", PLUGIN_SOURCE)

    def test_model_is_checked_before_any_download_and_retry_is_available(self):
        self.assertLess(STARTUP.index("SmeLocalModel.status()"), STARTUP.index("SmeLocalModel.ensureModel()"))
        self.assertIn("retry.onclick", STARTUP)
        self.assertIn("proceed.onclick=finish", STARTUP)


class AssistantSuggestionsTests(unittest.TestCase):
    def test_suggestions_are_rendered_even_when_an_existing_conversation_is_restored(self):
        opening = SOURCE.split("function smeAssistantOpen()", 1)[1].split(
            "function smeAssistantPrepareBudgetDraft", 1
        )[0]
        self.assertIn(
            "smeAssistantAppendWelcome(state,context,firstName)}\n  smeAssistantSuggestions()",
            opening,
        )

    def test_primary_and_expanded_suggestions_remain_available(self):
        suggestions = SOURCE.split("function smeAssistantSuggestions()", 1)[1].split(
            "function smeAssistantFormatAlertSummary", 1
        )[0]
        self.assertIn("Organizar día", suggestions)
        self.assertIn("Ver pendientes", suggestions)
        self.assertIn("Preparar un presupuesto", suggestions)
        self.assertIn("Buscar un cliente", suggestions)
        self.assertIn("Mostrar más sugerencias", suggestions)
        self.assertIn("smeAssistantMoreMenu", suggestions)


class AssistantThinkingIndicatorTests(unittest.TestCase):
    def test_thinking_indicator_is_accessible_animated_and_not_saved_as_chat_message(self):
        self.assertIn(".sme-assistant-thinking{", SOURCE)
        self.assertIn(".sme-assistant-thinking-dots", SOURCE)
        self.assertIn("@keyframes smeThinkingPulse", SOURCE)
        self.assertIn("aria-live','polite'", SOURCE)
        show = SOURCE.split("function smeAssistantShowThinking", 1)[1].split(
            "function smeAssistantHideThinking", 1
        )[0]
        self.assertIn("data-assistant-thinking", show)
        self.assertIn("Estoy revisando tu consulta", show)
        append = SOURCE.split("function smeAssistantAppend(", 1)[1].split(
            "function smeAssistantSuggestions", 1
        )[0]
        self.assertIn("if(who==='assistant')smeAssistantHideThinking()", append)

    def test_indicator_remains_visible_through_local_model_load_and_generation(self):
        orchestrator = SOURCE.split("async function smeAssistantOrchestrate", 1)[1].split(
            "function smeAssistantReply", 1
        )[0]
        self.assertIn("smeAssistantShowThinking('Estoy revisando tu consulta…')", orchestrator)
        self.assertIn("smeAssistantShowThinking('Estoy preparando la respuesta…')", orchestrator)
        self.assertIn("smeAssistantShowThinking('Estoy pensando cómo ayudarte…')", orchestrator)
        self.assertIn("smeAssistantShowThinking('Estoy elaborando la respuesta…')", orchestrator)
        self.assertIn("await plugin.generate({prompt,requestId})", orchestrator)


class AssistantBackgroundDownloadFlowTests(unittest.TestCase):
    def test_assistant_does_not_wait_for_the_entire_model_download_before_replying(self):
        orchestrator = SOURCE.split("async function smeAssistantOrchestrate", 1)[1].split(
            "function smeAssistantReply", 1
        )[0]
        self.assertIn("const download=await plugin.ensureModel()", orchestrator)
        self.assertIn("download&&download.installed", orchestrator)
        self.assertIn("La inteligencia local se está descargando en segundo plano", orchestrator)
        self.assertIn("return smeAssistantHandleLocalIntent(raw,true)", orchestrator)
        self.assertIn("await plugin.generate({prompt,requestId})", orchestrator)

    def test_resume_checks_download_manager_and_loads_verified_model(self):
        self.assertIn("document.addEventListener('visibilitychange'", STARTUP)
        self.assertIn("SmeLocalModel.status()", STARTUP)
        self.assertIn("if(state&&state.installed)return SmeLocalModel.load()", STARTUP)
        self.assertIn("DownloadManager.STATUS_SUCCESSFUL", PLUGIN_SOURCE)
        self.assertIn("manager.remove(downloadId)", PLUGIN_SOURCE)


class AssistantMemoryTests(unittest.TestCase):
    def test_history_is_scoped_to_the_authenticated_user(self):
        self.assertIn("function smeAssistantMemoryKey()", SOURCE)
        self.assertIn("if(!user)return ''", SOURCE)
        self.assertIn("user.id||user.username", SOURCE)
        self.assertIn("'sme_assistant_history_v1_'+identity", SOURCE)

    def test_messages_are_persisted_with_a_bounded_local_history(self):
        self.assertIn("const SME_ASSISTANT_MEMORY_LIMIT=40", SOURCE)
        self.assertIn("function smeAssistantPersistConversation()", SOURCE)
        self.assertIn("localStorage.setItem(key,JSON.stringify({version:1", SOURCE)
        append = SOURCE.split("function smeAssistantAppend(", 1)[1].split(
            "function smeAssistantSuggestions", 1
        )[0]
        self.assertIn("smeAssistantPersistConversation()", append)
        self.assertIn("slice(-SME_ASSISTANT_MEMORY_LIMIT)", SOURCE)

    def test_saved_messages_are_restored_as_text_not_html(self):
        restore = SOURCE.split("function smeAssistantRestoreConversation()", 1)[1].split(
            "function smeAssistantResetConversation()", 1
        )[0]
        self.assertIn("localStorage.getItem(key)", restore)
        self.assertIn("smeAssistantMessageRow(message.who,message.text)", restore)
        self.assertNotIn("item.innerHTML", restore)
        self.assertIn("smeAssistantRestoreConversation()", SOURCE.split(
            "function smeAssistantOpen()", 1
        )[1].split("function smeAssistantPrepareBudgetDraft", 1)[0])

    def test_conversation_reset_does_not_delete_persistent_history(self):
        reset = SOURCE.split("function smeAssistantResetConversation()", 1)[1].split(
            "function smeAssistantNormalize", 1
        )[0]
        self.assertIn("smeAssistantLoadedUserKey=null", reset)
        self.assertNotIn("localStorage.removeItem", reset)
        self.assertNotIn("localStorage.clear", reset)


    def test_short_lived_workflow_context_is_scoped_and_expires(self):
        persist = SOURCE.split("function smeAssistantPersistConversation()", 1)[1].split(
            "function smeAssistantRestoreConversation()", 1
        )[0]
        restore = SOURCE.split("function smeAssistantRestoreConversation()", 1)[1].split(
            "function smeAssistantResetConversation()", 1
        )[0]
        self.assertIn("contextMemory:context", persist)
        self.assertIn("String(savedContext.userId||'')===String(smeCurrentUser&&smeCurrentUser.id||'')", restore)
        self.assertIn("Date.now()-Number(savedContext.at)<7*24*60*60*1000", restore)
        self.assertIn("workId", restore)
        self.assertIn("vehicleId", restore)
        self.assertIn("budgetId", restore)


class AssistantPromptContextTests(unittest.TestCase):
    def test_model_receives_device_local_datetime_and_timezone(self):
        request = SOURCE.split("function smeAssistantBuildReasoningRequest", 1)[1].split(
            "async function smeAssistantOrchestrate", 1
        )[0]
        self.assertIn("new Date().toLocaleString('es-AR'", request)
        self.assertIn("timeZone:Intl.DateTimeFormat().resolvedOptions().timeZone", request)

    def test_greeting_rules_use_local_time_and_default_to_neutral_when_missing(self):
        request = SOURCE.split("function smeAssistantBuildReasoningRequest", 1)[1].split(
            "async function smeAssistantOrchestrate", 1
        )[0]
        self.assertIn("La fecha y hora local informadas en el contexto", request)
        self.assertIn("usá un saludo neutro o no saludes", request)
        self.assertIn("Respondé siempre en español rioplatense", request)


    def test_reasoning_prompt_is_bounded_for_the_3072_token_phone_context(self):
        request = SOURCE.split("function smeAssistantBuildReasoningRequest", 1)[1].split(
            "async function smeAssistantOrchestrate", 1
        )[0]
        self.assertIn("smeAssistantRelevantKnowledge(raw).slice(0,3)", request)
        self.assertIn("safeText(item.record.contenido,320)", request)
        self.assertIn("smeAssistantMessages.slice(0,-1).slice(-8)", request)
        self.assertIn("safeText(message.text,600)", request)
        self.assertIn("userMessage:safeText(raw,1000)", request)
        self.assertIn("contextTokens:3072", request)


class AssistantWelcomeTests(unittest.TestCase):
    def test_welcome_uses_argentina_timezone_and_night_greeting_before_five(self):
        welcome = SOURCE.split("function smeAssistantAppendWelcome", 1)[1].split(
            "function ", 1
        )[0]
        self.assertIn("timeZone:'America/Argentina/Buenos_Aires'", welcome)
        self.assertIn("hour>=5&&hour<12?'¡Buen día':hour>=12&&hour<20?'¡Buenas tardes':'¡Buenas noches'", welcome)
        self.assertNotIn("new Date().getHours()", welcome)

    def test_restored_assistant_messages_rebuild_direct_alert_links(self):
        restore = SOURCE.split("function smeAssistantRestoreConversation", 1)[1].split(
            "function smeAssistantResetConversation", 1
        )[0]
        self.assertIn("smeAssistantMessageRow(message.who,message.text)", restore)
        self.assertIn("className='sme-assistant-inline-ref'", SOURCE)
        self.assertIn("dataset.assistantAlertKey=target.key", SOURCE)

    def test_all_assistant_replies_linkify_any_active_notification_not_only_welcome(self):
        append = SOURCE.split("function smeAssistantAppend(", 1)[1].split(
            "function smeAssistantSuggestions", 1
        )[0]
        helper = SOURCE.split("function smeAssistantAlertCollection", 1)[1].split(
            "function smeAssistantAppendWelcome", 1
        )[0]
        self.assertIn("smeAssistantMessageRow(who,messageText)", append)
        self.assertIn("smeAssistantReadObservations()", helper)
        self.assertIn("smeAssistantAlertCollection(item.category)", helper)
        self.assertIn("while(cursor<raw.length)", helper)
        self.assertIn("smeAssistantCan(item.category,'view')", helper)

    def test_alert_navigation_uses_module_collection_and_preserves_related_context(self):
        collection = SOURCE.split("function smeAssistantAlertCollection", 1)[1].split(
            "function smeAssistantFindAlertTarget", 1
        )[0]
        opening = SOURCE.split("function smeAssistantOpenAlertTarget", 1)[1].split(
            "function smeAssistantShowAlertMenu", 1
        )[0]
        self.assertIn("SME_ASSISTANT_MODULES.find", collection)
        self.assertIn("Array.isArray(db[collection])", collection)
        self.assertIn("smeAssistantAlertCollection(target.category)", opening)
        self.assertIn("related.vehicleId=related.vehicleId", opening)
        self.assertIn("related.clientId=related.clientId", opening)
        self.assertIn("[data-assistant-record-id],[data-record-id]", opening)


    def test_alertable_record_cards_expose_a_shared_direct_navigation_identifier(self):
        list_page = SOURCE.split("function listPage", 1)[1].split(
            "function recepcionPage", 1
        )[0]
        reception = SOURCE.split("function recepcionPage", 1)[1].split(
            "function diagnosticoPage", 1
        )[0]
        diagnosis = SOURCE.split("function diagnosticoPage", 1)[1].split(
            "function recordTitle", 1
        )[0]
        parts = SOURCE.split("function smeRepuestosQuickPage", 1)[1].split(
            "function smeRepuestosHubPage", 1
        )[0]
        self.assertIn("data-assistant-record-id", list_page)
        self.assertIn("data-assistant-record-id", reception)
        self.assertIn("data-assistant-record-id", diagnosis)
        self.assertIn("data-assistant-record-id", parts)


class AssistantAlertFollowupTests(unittest.TestCase):
    def test_natural_followups_keep_the_active_alert_context(self):
        orchestrator = SOURCE.split("async function smeAssistantOrchestrate", 1)[1].split(
            "function smeAssistantReply", 1
        )[0]
        local_intent = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split(
            "function ", 1
        )[0]
        self.assertIn("activeAlertContinuation", orchestrator)
        self.assertIn("activeAlertContinuation?{intent:'active_alert_conversation',confidence:0.95,requiresModel:true,activeAlert:true}", orchestrator)
        self.assertIn("const asksAlertHelp=!!smeAssistantCurrentAlertContext", local_intent)
        self.assertIn("smeAssistantCurrentAlertContext", local_intent)

    def test_missing_parts_order_advice_checks_current_link_before_recommending(self):
        local_intent = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split(
            "function ", 1
        )[0]
        self.assertIn("work_parts_order_missing", local_intent)
        self.assertIn("smeAssistantCan(context.category,'view')", local_intent)
        self.assertIn("pedidosRepuestos", local_intent)
        self.assertIn("No modifiqué ningún registro", local_intent)


class AssistantAlertContextContinuityTests(unittest.TestCase):
    def test_natural_acceptance_keeps_the_current_alert_as_the_topic(self):
        orchestrator = SOURCE.split("async function smeAssistantOrchestrate", 1)[1].split(
            "function smeAssistantReply", 1
        )[0]
        local_intent = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split(
            "function ", 1
        )[0]
        self.assertIn("activeAlertContinuation", orchestrator)
        self.assertIn("!!smeAssistantCurrentAlertContext", orchestrator)
        self.assertIn("const asksAlertHelp=!!smeAssistantCurrentAlertContext", local_intent)

    def test_alert_context_is_persisted_and_reconstructed_after_app_restart(self):
        welcome = SOURCE.split("function smeAssistantAppendWelcome", 1)[1].split(
            "function smeAssistantOpenAlertTarget", 1
        )[0]
        restore = SOURCE.split("function smeAssistantRestoreConversation", 1)[1].split(
            "function smeAssistantResetConversation", 1
        )[0]
        self.assertIn("alertKey:smeAssistantCurrentAlertContext.key", welcome)
        self.assertIn("smeAssistantPersistConversation()", welcome)
        self.assertIn("smeAssistantCurrentAlertContext={key:finding.key", restore)
        self.assertIn("smeAssistantCan(finding.category,'view')", restore)


class AssistantSemanticContinuityTests(unittest.TestCase):
    def test_active_alert_continuity_does_not_depend_on_a_fixed_phrase_list(self):
        orchestrator = SOURCE.split("async function smeAssistantOrchestrate", 1)[1].split(
            "function smeAssistantReply", 1
        )[0]
        self.assertIn("!!smeAssistantCurrentAlertContext", orchestrator)
        self.assertIn("activeAlertContinuation", orchestrator)
        self.assertIn("explicitTopicChange", orchestrator)
        self.assertNotIn("alertFollowup=", orchestrator)

    def test_user_can_explicitly_switch_to_another_workshop_topic(self):
        orchestrator = SOURCE.split("async function smeAssistantOrchestrate", 1)[1].split(
            "function smeAssistantReply", 1
        )[0]
        for topic in ("presupuesto", "cliente", "vehiculo", "recepcion", "caja", "clima", "diagnostico"):
            self.assertIn(topic, orchestrator)

    def test_active_alert_response_reads_the_live_work_order_and_parts_request(self):
        local_intent = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split(
            "function ", 1
        )[0]
        self.assertIn("smeAssistantCurrentAlertContext", local_intent)
        self.assertIn("(db.trabajos||[])", local_intent)
        self.assertIn("(db.pedidosRepuestos||[])", local_intent)
        self.assertIn("No modifiqué ningún registro", local_intent)


class AssistantModelContextTests(unittest.TestCase):
    def test_active_alert_and_linked_parts_orders_are_included_in_model_context(self):
        request = SOURCE.split("function smeAssistantBuildReasoningRequest", 1)[1].split(
            "async function smeAssistantOrchestrate", 1
        )[0]
        self.assertIn("activeAlert:alertContext", request)
        self.assertIn("relatedPartsOrders:parts", request)
        self.assertIn("smeAssistantCurrentAlertContext", request)
        self.assertIn("slice(-8)", request)
        self.assertIn("safeText(message.text,600)", request)

    def test_active_alert_conversation_is_sent_to_the_local_model(self):
        orchestrator = SOURCE.split("async function smeAssistantOrchestrate", 1)[1].split(
            "function smeAssistantReply", 1
        )[0]
        self.assertIn("requiresModel:true,activeAlert:true", orchestrator)
        self.assertIn("plugin.generate({prompt,requestId})", orchestrator)
        self.assertIn("smeAssistantHandleLocalIntent(raw,true)", orchestrator)


class AssistantNaturalLanguagePolicyTests(unittest.TestCase):
    def test_system_prompt_requires_paraphrase_synonym_and_correction_understanding(self):
        request = SOURCE.split("function smeAssistantBuildReasoningRequest", 1)[1].split(
            "async function smeAssistantOrchestrate", 1
        )[0]
        for phrase in ("sinónimos", "modismos argentinos", "errores de tipeo", "frases incompletas",
                       "respuestas breves", "aceptá la corrección", "una sola pregunta breve"):
            self.assertIn(phrase, request)



class AssistantTopicManagementTests(unittest.TestCase):
    def test_assistant_header_offers_new_topic_and_history_without_replacing_assistant(self):
        self.assertIn('id="smeAssistantNewTopic"', SOURCE)
        self.assertIn('id="smeAssistantTopicHistory"', SOURCE)
        self.assertIn('id="smeAssistantPanel"', SOURCE)
        self.assertIn('id="smeAssistantLauncher"', SOURCE)

    def test_new_topic_archives_messages_and_clears_only_visible_conversation(self):
        archive = SOURCE.split("function smeAssistantArchiveCurrentTopic()", 1)[1].split(
            "function smeAssistantRestoreConversation()", 1
        )[0]
        self.assertIn("smeAssistantMessages.slice()", archive)
        self.assertIn("smeAssistantStartNewTopic", archive)
        self.assertIn("smeAssistantContextMemory=null", archive)
        self.assertIn("smeAssistantPersistConversation()", archive)
        self.assertIn("smeAssistantArchiveCurrentTopic()", archive)
        self.assertNotIn("Tema anterior guardado", archive)

    def test_topic_history_restores_previous_messages_and_context(self):
        restore = SOURCE.split("function smeAssistantRestoreTopic(id)", 1)[1].split(
            "function smeAssistantRestoreConversation()", 1
        )[0]
        self.assertIn("topic.messages", restore)
        self.assertIn("topic.contextMemory", restore)
        self.assertIn("smeAssistantMessageRow(message.who,message.text)", restore)
        self.assertNotIn("item.innerHTML", restore)
        self.assertIn("smeAssistantRenderAssistantText(item,text)", SOURCE)
        self.assertIn("smeAssistantPersistConversation()", restore)

    def test_topics_are_saved_per_user_and_bounded(self):
        archive = SOURCE.split("function smeAssistantArchiveKey()", 1)[1].split(
            "function smeAssistantRestoreConversation()", 1
        )[0]
        self.assertIn("smeAssistantMemoryKey()", archive)
        self.assertIn("SME_ASSISTANT_ARCHIVE_LIMIT=30", SOURCE)
        self.assertIn("items.slice(0,SME_ASSISTANT_ARCHIVE_LIMIT)", archive)

    def test_switching_topic_archives_current_before_loading_selected_topic(self):
        restore = SOURCE.split("function smeAssistantRestoreTopic(id)", 1)[1].split(
            "function smeAssistantRestoreConversation()", 1
        )[0]
        self.assertLess(restore.index("smeAssistantArchiveCurrentTopic()"), restore.index("smeAssistantReadTopics()"))


    def test_restoring_archived_topic_rebuilds_active_alert_context_with_permissions(self):
        restore = SOURCE.split("function smeAssistantRestoreTopic(id)", 1)[1].split(
            "function smeAssistantRestoreConversation()", 1
        )[0]
        self.assertIn("smeAssistantReadObservations()", restore)
        self.assertIn("smeAssistantAlertCollection(finding.category)", restore)
        self.assertIn("smeAssistantCan(finding.category,'view')", restore)
        self.assertIn("smeAssistantCurrentAlertContext={key:finding.key", restore)



class AssistantBackgroundResponseRecoveryTests(unittest.TestCase):
    def test_native_model_persists_generation_state_and_answer_before_resolving_webview(self):
        self.assertIn('putString("generation_state", "running")', PLUGIN_SOURCE)
        self.assertIn('putString("generation_text", answer)', PLUGIN_SOURCE)
        self.assertIn('putString("generation_state", "completed")', PLUGIN_SOURCE)
        self.assertIn('public void getGenerationResult(PluginCall call)', PLUGIN_SOURCE)

    def test_web_layer_persists_request_and_recovers_it_when_app_returns(self):
        self.assertIn("smeAssistantSavePendingGeneration(requestId)", SOURCE)
        self.assertIn("smeAssistantRecoverPendingGeneration()", SOURCE)
        self.assertIn("SmeLocalModel.getGenerationResult", SOURCE)
        self.assertIn("smeAssistantCompletePendingGeneration", SOURCE)
        self.assertIn("if(!document.hidden){smeAssistantRefreshIndicator();smeAssistantCompanionPlanRest();void smeAssistantRecoverPendingGeneration()}", SOURCE)

    def test_recovered_response_is_deduplicated_and_scoped_to_current_user(self):
        self.assertIn("smeAssistantPendingGenerationKey()", SOURCE)
        self.assertIn("String(item.userId)===String(smeCurrentUser&&smeCurrentUser.id||'')", SOURCE)
        self.assertIn("if(!pending||pending.requestId!==String(requestId))return false", SOURCE)

if __name__ == "__main__":
    unittest.main(verbosity=2)
