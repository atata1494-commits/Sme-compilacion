"""Regresión: el asistente debe resolver herramientas mediante el registro central."""
from pathlib import Path
import unittest

SOURCE = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")


class AssistantToolRegistryTests(unittest.TestCase):
    def test_registry_has_only_declared_local_tools(self):
        for tool in (
            "get_workshop_status",
            "get_approved_knowledge",
            "open_module",
            "prepare_budget_draft",
        ):
            self.assertIn(tool + ":{", SOURCE)

    def test_workshop_status_intent_uses_permission_checked_registry(self):
        self.assertIn("smeAssistantInvokeTool('get_workshop_status')", SOURCE)
        self.assertIn("module:'any_operational'", SOURCE)
        self.assertIn("no_operational_module_permitted", SOURCE)


    def test_primary_suggestion_is_classified_as_local_workshop_status_before_model(self):
        classifier = SOURCE.split("function smeAssistantClassifyIntent(raw)", 1)[1].split(
            "const SME_ASSISTANT_REASONING_PROVIDER", 1
        )[0]
        phrase_rule = classifier.index("que necesita atencion ahora")
        generic_open_question = classifier.index("intent:'open_question'")
        self.assertLess(phrase_rule, generic_open_question)
        self.assertIn("intent:'workshop_status',confidence:0.98,requiresModel:false", classifier)
        handler = SOURCE.split("function smeAssistantHandleLocalIntent(raw,alreadyAppended=false)", 1)[1].split(
            "function smeShowContextHelp", 1
        )[0]
        self.assertIn("has('que necesita atencion ahora','que necesita atencion','ver pendientes'", handler)
        self.assertIn("smeAssistantStatus().observations", handler)

    def test_budget_draft_uses_registry_and_remains_unsaved(self):
        self.assertIn("smeAssistantInvokeTool('prepare_budget_draft',{raw})", SOURCE)
        self.assertIn("Todavía no guardé nada.", SOURCE)

    def test_approved_knowledge_uses_registry(self):
        self.assertIn("smeAssistantInvokeTool('get_approved_knowledge',{query:raw})", SOURCE)
        self.assertIn("smeAssistantApprovedKnowledge()", SOURCE)

    def test_assistant_explains_verified_sme_module_purpose_and_limits(self):
        self.assertIn("const SME_ASSISTANT_MODULE_GUIDE=Object.freeze({", SOURCE)
        for module in ("clientes", "vehiculos", "trabajos", "recepciones", "diagnosticos",
                       "presupuestos", "pedidosRepuestos", "tareas", "avisos", "agenda",
                       "caja", "cuentas", "asistencias", "respaldos", "actividad"):
            self.assertIn(module + ":{purpose:", SOURCE)
        self.assertIn("function smeAssistantExplainModule(module)", SOURCE)
        self.assertIn("function smeAssistantModuleHelpRequest(query)", SOURCE)
        handler = SOURCE.split("function smeAssistantHandleLocalIntent(raw,alreadyAppended=false)", 1)[1].split("function smeShowContextHelp", 1)[0]
        self.assertLess(handler.index("smeAssistantModuleHelpRequest(query)"), handler.index("if(has('crear','nuevo'"))
        self.assertIn("No inventa datos de contacto", SOURCE)
        self.assertIn("Marcar como visto no significa que el problema esté resuelto", SOURCE)
        self.assertIn("no tengo una guía funcional verificada", SOURCE)

    def test_vehicle_diagnosis_uses_history_and_approved_knowledge(self):
        self.assertIn("function smeAssistantAnalyzeVehicleHistory(context,query)", SOURCE)
        self.assertIn("smeAssistantCan('diagnosticos','view')", SOURCE)
        self.assertIn("smeAssistantRelevantKnowledge(query)", SOURCE)
        self.assertIn("asksDiagnosis", SOURCE)
        self.assertIn("No voy a presentar una causa como confirmada sin mediciones o inspección.", SOURCE)
        self.assertIn("qué comprobaciones ya hiciste", SOURCE)

    def test_related_record_lookup_respects_each_module_permission(self):
        self.assertIn("function smeAssistantDescribeRelatedContext(context)", SOURCE)
        self.assertIn("smeAssistantCan('trabajos','view')", SOURCE)
        self.assertIn("smeAssistantCan('vehiculos','view')", SOURCE)
        self.assertIn("smeAssistantCan('clientes','view')", SOURCE)
        self.assertIn("smeAssistantCan('presupuestos','view')", SOURCE)
        self.assertIn("smeAssistantCan('pedidosRepuestos','view')", SOURCE)
        self.assertIn("asksRelated", SOURCE)
        self.assertIn("No voy a asumir que existe por compartir un vehículo o un cliente.", SOURCE)

    def test_opened_alert_keeps_record_context_for_natural_followups(self):
        self.assertIn("alertCategory:target.category,alertRecordId:String(record.id)", SOURCE)
        self.assertIn("activeAlertContinuation", SOURCE)
        self.assertIn("explicitTopicChange", SOURCE)
        self.assertIn("const asksAlertHelp=!!smeAssistantCurrentAlertContext", SOURCE)
        self.assertIn("if(asksAlertHelp&&smeAssistantCurrentAlertContext)", SOURCE)
        self.assertIn("Siguiente paso sugerido:", SOURCE)

    def test_open_recommendation_questions_analyze_current_records_without_writing(self):
        self.assertIn("if(has('que me recomendas'", SOURCE)
        self.assertIn("const status=smeAssistantStatus()", SOURCE)
        self.assertIn("status.observations.filter(item=>item.status==='pending'", SOURCE)
        self.assertIn("Siguiente paso sugerido:", SOURCE)
        self.assertIn("no hice cambios", SOURCE)

    def test_unknown_or_unauthorized_tools_are_rejected(self):
        self.assertIn("unknown_tool", SOURCE)
        self.assertIn("permission_denied", SOURCE)
        self.assertIn("if(!permission.allowed)", SOURCE)
        self.assertIn("unknown_tool", SOURCE)

    def test_tool_results_have_uniform_metadata_and_error_shape(self):
        self.assertIn("function smeAssistantToolResult(toolName,tool,values={})", SOURCE)
        for field in ("tool:toolName", "ok:!!values.ok", "data:values.ok?values.data:null",
                      "error:values.ok?null:", "requiresConfirmation:!!values.requiresConfirmation",
                      "readOnly:!!(tool&&tool.readOnly)", "source:'local'", "timestamp:new Date().toISOString()"):
            self.assertIn(field, SOURCE)

    def test_tool_executor_wraps_success_failure_and_confirmation(self):
        self.assertIn("smeAssistantToolResult(toolName,tool,{ok:true,data:tool.run(safeArgs)})", SOURCE)
        self.assertIn("smeAssistantToolResult(toolName,tool,{ok:false,error:'tool_execution_failed'})", SOURCE)
        self.assertIn("requiresConfirmation:true", SOURCE)

    def test_tool_arguments_are_validated_before_permissions_and_execution(self):
        self.assertIn("function smeAssistantValidateToolArgs(toolName,args)", SOURCE)
        self.assertIn("const validation=smeAssistantValidateToolArgs(toolName,args)", SOURCE)
        self.assertIn("if(!validation.valid)", SOURCE)
        self.assertIn("const safeArgs=validation.args||{}", SOURCE)
        self.assertIn("tool.run(safeArgs)", SOURCE)

    def test_module_navigation_rejects_unknown_modules_and_actions(self):
        self.assertIn("SME_ASSISTANT_MODULES.some(module=>module.key===args.key)", SOURCE)
        self.assertIn("action!=='view'&&action!=='create'", SOURCE)
        self.assertIn("invalid_module_action", SOURCE)

    def test_text_arguments_have_type_and_length_limits(self):
        self.assertIn("typeof args.query!=='string'", SOURCE)
        self.assertIn("args.query.length>500", SOURCE)
        self.assertIn("typeof args.raw!=='string'", SOURCE)
        self.assertIn("args.raw.length>1200", SOURCE)
        self.assertIn("invalid_budget_request", SOURCE)

    def test_navigation_rechecks_permissions_and_reports_failure(self):
        self.assertIn("function smeAssistantNavigate(key,action='view')", SOURCE)
        self.assertIn("if(!smeAssistantCan(key,action))", SOURCE)
        self.assertIn("return {ok:false,error:'permission_denied'}", SOURCE)
        self.assertIn("return {ok:true,navigatedTo:key,action}", SOURCE)

    def test_reception_creation_requires_all_related_permissions(self):
        self.assertIn("smeAssistantCan('recepciones','edit')&&smeAssistantCan('trabajos','edit')&&smeAssistantCan('presupuestos','edit')", SOURCE)
        self.assertIn("return {ok:false,error:'reception_permissions_incomplete'}", SOURCE)

    def test_module_navigation_is_read_only(self):
        self.assertIn("open_module:{description:'Abrir un módulo habilitado para el usuario.',permission:{module:'dynamic',action:'view'},readOnly:true", SOURCE)

    def test_no_write_tool_is_registered(self):
        registry = SOURCE.split("const SME_ASSISTANT_TOOL_REGISTRY=", 1)[1].split("function smeAssistantToolPermission", 1)[0]
        self.assertNotIn("save_", registry)
        self.assertNotIn("delete_", registry)
        self.assertNotIn("requiresConfirmation:true", registry)


    def test_tool_argument_allowlists_reject_extra_fields(self):
        validator = SOURCE.split("function smeAssistantValidateToolArgs", 1)[1].split("function smeAssistantToolPermission", 1)[0]
        self.assertIn("const only=(allowed)=>keys.every(key=>allowed.includes(key))", validator)
        self.assertIn("only([])?{valid:true}", validator)
        self.assertIn("!only(['query'])", validator)
        self.assertIn("!only(['key','action'])", validator)
        self.assertIn("!only(['raw'])", validator)

    def test_tool_execution_checks_arguments_and_permissions_before_running(self):
        executor = SOURCE.split("function smeAssistantInvokeTool", 1)[1].split("function smeAssistantClassifyIntent", 1)[0]
        validation_pos = executor.index("smeAssistantValidateToolArgs(toolName,args)")
        permission_pos = executor.index("smeAssistantToolPermission(toolName,safeArgs)")
        run_pos = executor.index("tool.run(safeArgs)")
        self.assertLess(validation_pos, permission_pos)
        self.assertLess(permission_pos, run_pos)
        self.assertIn("if(!validation.valid)", executor)
        self.assertIn("if(!permission.allowed)", executor)

    def test_registry_contains_only_known_read_or_temporary_actions(self):
        registry = SOURCE.split("const SME_ASSISTANT_TOOL_REGISTRY=", 1)[1].split("function smeAssistantValidateToolArgs", 1)[0]
        expected = ("get_workshop_status", "get_approved_knowledge", "open_module", "prepare_budget_draft", "prepare_task_draft")
        for tool in expected:
            self.assertIn(tool + ":{", registry)
        self.assertEqual(registry.count(":{description:"), 5)
        self.assertIn("borrador temporal de presupuesto sin guardarlo", registry)
        self.assertIn("if(tool.requiresConfirmation)return", SOURCE)


    def test_action_proposals_are_memory_only_and_session_bound(self):
        self.assertIn("let smeAssistantSessionToken=newRecordId()", SOURCE)
        self.assertIn("let smeAssistantPendingActionProposals=new Map()", SOURCE)
        self.assertIn("function smeAssistantInvalidatePendingActions", SOURCE)
        self.assertIn("smeAssistantPendingActionProposals.clear()", SOURCE)
        self.assertIn("sessionToken:smeAssistantSessionToken", SOURCE)
        self.assertIn("userId:String(smeCurrentUser.id)", SOURCE)
        self.assertIn("smeAssistantInvalidatePendingActions('login')", SOURCE)
        self.assertIn("smeAssistantInvalidatePendingActions('logout')", SOURCE)
        self.assertIn("smeAssistantInvalidatePendingActions('account_switch')", SOURCE)

    def test_confirmation_is_single_use_expiring_and_rechecks_permissions(self):
        confirm = SOURCE.split("function smeAssistantConfirmActionProposal", 1)[1].split("function smeAssistantToolResult", 1)[0]
        consume = confirm.index("smeAssistantPendingActionProposals.delete(proposalId)")
        execute = confirm.index("tool.run(safeArgs)")
        self.assertLess(consume, execute)
        self.assertIn("proposal.sessionToken!==smeAssistantSessionToken", confirm)
        self.assertIn("proposal.userId!==String(smeCurrentUser.id)", confirm)
        self.assertIn("Date.now()>proposal.expiresAt", confirm)
        self.assertIn("smeAssistantValidateToolArgs(proposal.tool,proposal.args)", confirm)
        self.assertIn("smeAssistantToolPermission(proposal.tool,safeArgs)", confirm)
        self.assertIn("if(!permission.allowed)", confirm)

    def test_no_current_tool_can_create_a_mutating_proposal(self):
        registry = SOURCE.split("const SME_ASSISTANT_TOOL_REGISTRY=", 1)[1].split("function smeAssistantValidateToolArgs", 1)[0]
        self.assertNotIn("requiresConfirmation:true", registry)
        self.assertIn("if(!tool||tool.readOnly||!tool.requiresConfirmation", SOURCE)
        self.assertIn("tool_not_proposable", SOURCE)


    def test_action_proposal_ui_uses_text_content_and_explicit_controls(self):
        renderer = SOURCE.split("function smeAssistantRenderActionProposal", 1)[1].split("function smeAssistantCreateActionProposal", 1)[0]
        self.assertIn("description.textContent=proposal.summary", renderer)
        self.assertIn("dataset.assistantProposalCancel", renderer)
        self.assertIn("dataset.assistantProposalConfirm", renderer)
        self.assertIn("role','group'", renderer)
        self.assertNotIn("innerHTML", renderer)

    def test_proposal_controls_are_explicitly_handled_and_cancellation_removes_proposal(self):
        cancel = SOURCE.split("function smeAssistantCancelActionProposal", 1)[1].split("function smeAssistantRenderActionProposal", 1)[0]
        self.assertIn("smeAssistantPendingActionProposals.delete(proposalId)", cancel)
        self.assertIn("card?.remove()", cancel)
        init = SOURCE.split("function smeAssistantInit()", 1)[1].split("function smeShowContextHelp", 1)[0]
        self.assertIn("data-assistant-proposal-cancel", init)
        self.assertIn("data-assistant-proposal-confirm", init)
        self.assertIn("smeAssistantConfirmActionProposal", init)

    def test_proposal_creation_renders_only_after_storage_in_session_memory(self):
        create = SOURCE.split("function smeAssistantCreateActionProposal", 1)[1].split("function smeAssistantConfirmActionProposal", 1)[0]
        self.assertLess(create.index("smeAssistantPendingActionProposals.set"), create.index("smeAssistantRenderActionProposal"))


    def test_task_draft_is_temporary_validated_and_never_persisted(self):
        registry = SOURCE.split("const SME_ASSISTANT_TOOL_REGISTRY=", 1)[1].split("function smeAssistantValidateToolArgs", 1)[0]
        self.assertIn("prepare_task_draft:", registry)
        self.assertIn("permission:{module:'tareas',action:'edit'}", registry)
        self.assertIn("readOnly:true,requiresConfirmation:false", registry)
        validator = SOURCE.split("function smeAssistantValidateToolArgs", 1)[1].split("function smeAssistantToolPermission", 1)[0]
        self.assertIn("invalid_task_title", validator)
        self.assertIn("invalid_task_fields", validator)
        helper = SOURCE.split("function smeAssistantPrepareTaskDraft", 1)[1].split("function smeAssistantInvokeTool", 1)[0]
        self.assertIn("persisted:false", helper)
        self.assertIn("responsibleUserId:null", helper)
        self.assertNotIn("db.tareas.push", helper)
        self.assertNotIn("save()", helper)

    def test_task_draft_intent_requires_edit_permission_and_discard_is_ephemeral(self):
        handler = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split("function smeShowContextHelp", 1)[0]
        self.assertIn("has('crear tarea','nueva tarea'", handler)
        self.assertIn("smeAssistantCan('tareas','edit')", handler)
        self.assertIn("discardAssistantTaskDraft", handler)
        self.assertIn("smeAssistantTaskDraft=null", handler)


    def test_task_draft_is_bound_to_session_and_expires(self):
        invalidation = SOURCE.split("function smeAssistantInvalidatePendingActions", 1)[1].split("function smeAssistantCancelActionProposal", 1)[0]
        self.assertIn("smeAssistantTaskDraft=null", invalidation)
        helper = SOURCE.split("function smeAssistantPrepareTaskDraft", 1)[1].split("function smeAssistantInvokeTool", 1)[0]
        self.assertIn("authentication_required", helper)
        self.assertIn("sessionToken:smeAssistantSessionToken", helper)
        self.assertIn("userId:String(smeCurrentUser.id)", helper)
        self.assertIn("expiresAt:Date.now()+10*60*1000", helper)
        task_handler = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split("if(has('presupuesto'", 1)[0]
        self.assertIn("crear", task_handler)


    def test_active_budget_draft_answers_completeness_before_generic_follow_up(self):
        handler = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split("function smeShowContextHelp", 1)[0]
        self.assertIn("smeAssistantSummarizeBudgetDraft()", handler)
        self.assertIn("estado del borrador", handler)
        self.assertLess(handler.index("smeAssistantSummarizeBudgetDraft()"), handler.index("smeAssistantResolveFollowUp(raw)"))
        summary = SOURCE.split("function smeAssistantSummarizeBudgetDraft()", 1)[1].split("function smeAssistantUpdateBudgetDraft(raw)", 1)[0]
        for field in ("trabajoOrientativo", "vehiculoReferencia", "estimacionMinima", "clienteId", "_clientReference"):
            self.assertIn(field, summary)
        self.assertIn("no se asignó ningún precio automáticamente", summary)
        self.assertIn("Todavía no se guardó ningún presupuesto.", SOURCE)

    def test_assistant_message_input_is_slightly_shorter_without_changing_panel_geometry(self):
        self.assertIn('#smeAssistantPanel .sme-assistant-compose input{padding:8px 10px;min-height:42px;line-height:1.25;font-size:14px}', SOURCE)
        self.assertIn('height:min(76vh,680px)', SOURCE)
        self.assertIn('width:calc(100vw - 16px)', SOURCE)

    def test_send_control_is_a_centered_subtle_gold_icon_without_button_plate(self):
        compose = SOURCE.split('<form class="sme-assistant-compose"', 1)[1].split('</form>', 1)[0]
        self.assertIn('class="sme-assistant-send"', compose)
        self.assertIn('<svg viewBox="0 0 24 24"', compose)
        self.assertIn('.sme-assistant-compose button.sme-assistant-send{', SOURCE)
        self.assertIn('place-items:center', SOURCE)
        self.assertIn('background:transparent!important;border:0!important', SOURCE)
        self.assertIn('color:#dfbd82', SOURCE)

    def test_alert_badge_survives_assistant_minimization_and_is_accessible(self):
        self.assertIn('id="smeAssistantRestoreBadge"', SOURCE)
        refresh = SOURCE.split('function smeAssistantRefreshIndicator()', 1)[1].split('let smeAssistantRecognition', 1)[0]
        self.assertIn("launcher.hidden=!authenticated||minimized;", refresh)
        self.assertIn('[badge,restoreBadge].forEach(node=>', refresh)
        self.assertIn("restore.setAttribute('aria-label','Mostrar '+label)", refresh)
        self.assertIn('smeAssistantRefreshIndicator();', SOURCE.split('function smeAssistantSetMinimized(minimized)',1)[1].split('function smeAssistantRefreshIndicator()',1)[0])

    def test_assistant_remains_available_across_the_authenticated_app(self):
        refresh = SOURCE.split('function smeAssistantRefreshIndicator()', 1)[1].split('let smeAssistantRecognition', 1)[0]
        self.assertIn('const authenticated=!!(smeAuthenticated&&smeCurrentUser);', refresh)
        self.assertIn('launcher.hidden=!authenticated||minimized;', refresh)
        self.assertIn('restore.hidden=!authenticated||!minimized;', refresh)
        self.assertNotIn('contextualPages', refresh)
        self.assertNotIn('contextAllowed', refresh)

    def test_initial_alert_summary_uses_correct_singular_and_clean_punctuation(self):
        formatter = SOURCE.split("function smeAssistantFormatAlertSummary", 1)[1].split("function smeAssistantStatus", 1)[0]
        self.assertIn("list.length===1?' asunto':' asuntos'", formatter)
        self.assertIn("replace(/[.!?…]+$/,'')", formatter)
        self.assertIn("items.join(' · ')+'. Los vemos por partes.'", formatter)
        self.assertIn("smeAssistantFormatAlertSummary(alerts)", SOURCE)
        self.assertIn("smeAssistantAppendWelcome(state,context,firstName)", SOURCE)
        self.assertNotIn("asunto(s)", SOURCE)

    def test_greeting_after_initial_introduction_does_not_repeat_full_presentation(self):
        handler = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split("function smeAssistantIsMinimized", 1)[0]
        self.assertIn("const greetedBefore=smeAssistantMessages.some", handler)
        self.assertIn("greetedBefore?'¡Hola de nuevo! ¿Qué necesitás resolver?'", handler)
        self.assertIn("message.text.includes('Soy el Asistente SME.')", handler)

    def test_simple_greetings_are_handled_locally_without_model_fallback(self):
        classifier = SOURCE.split("function smeAssistantClassifyIntent", 1)[1].split("function smeAssistantReply", 1)[0]
        handler = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split("function smeAssistantIsMinimized", 1)[0]
        self.assertIn("intent:'greeting'", classifier)
        self.assertIn("requiresModel:false", classifier)
        self.assertIn("¡Hola! ¿Qué necesitás resolver en el taller?", handler)
        self.assertIn("if(/^(hola|buen dia|buenas|buenas tardes|buenas noches|que tal|como estas|como va)$/.test(query))", handler)
        self.assertIn("No tengo información suficiente para responder eso con seguridad.", handler)
        self.assertNotIn("no hay un modelo generativo conectado", handler)


    def test_assistant_own_observations_are_user_scoped_and_local(self):
        self.assertIn("const SME_ASSISTANT_OBSERVATIONS_KEY='sme_assistant_observations_v1:'", SOURCE)
        self.assertIn("function smeAssistantObservationKey()", SOURCE)
        self.assertIn("return uid?SME_ASSISTANT_OBSERVATIONS_KEY+uid:''", SOURCE)
        self.assertIn("function smeAssistantReadObservations()", SOURCE)
        self.assertIn("function smeAssistantWriteObservations(items)", SOURCE)
        self.assertIn("items.slice(-100)", SOURCE)

    def test_assistant_review_flags_only_objective_work_order_link_errors(self):
        review = SOURCE.split("function smeAssistantReviewRecords()", 1)[1].split("function smeAssistantSyncObservations()", 1)[0]
        self.assertIn("smeAssistantCan('trabajos','view')", review)
        self.assertIn("work_vehicle_missing", review)
        self.assertIn("work_client_missing", review)
        self.assertIn("work_owner_mismatch", review)
        self.assertNotIn("diagnostico", review)
        self.assertNotIn("estado==='Finalizado'", review)

    def test_assistant_observations_resolve_when_the_issue_disappears(self):
        sync = SOURCE.split("function smeAssistantSyncObservations()", 1)[1].split("function smeAssistantSetAlertState", 1)[0]
        self.assertIn("status:'resolved'", sync)
        self.assertIn("resolvedAt:now", sync)
        self.assertIn("item.status==='reviewed'||item.status==='dismissed'", sync)
        self.assertIn("active.delete(item.key)", sync)

    def test_alert_state_actions_are_user_scoped_and_never_modify_business_records(self):
        status = SOURCE.split("function smeAssistantSetAlertState", 1)[1].split("function smeAssistantRenderObservations", 1)[0]
        self.assertIn("['reviewed','pending'].includes(status)", status)
        self.assertIn("snoozedUntil", status)
        self.assertIn("smeAssistantWriteObservations(items)", status)
        self.assertNotIn("db.", status)
        self.assertNotIn("save()", status)

    def test_assistant_alerts_are_inline_links_with_long_press_actions_not_observation_cards(self):
        opener = SOURCE.split("function smeAssistantOpen()", 1)[1].split("function smeAssistantPrepareBudgetDraft", 1)[0]
        self.assertIn("smeAssistantAppendWelcome(state,context,firstName)", opener)
        self.assertNotIn("smeAssistantRenderObservations()", opener)
        self.assertIn("sme-assistant-inline-ref", SOURCE)
        self.assertIn("smeAssistantShowAlertMenu", SOURCE)
        self.assertIn("Postergar 1 h", SOURCE)
        self.assertIn("Hasta mañana", SOURCE)
        self.assertNotIn("Marcar revisado", SOURCE)
        self.assertNotIn("Observaciones para revisar", SOURCE)
        self.assertNotIn("smeAssistantSetObservationStatus", SOURCE)

    def test_alert_badge_respects_reviewed_and_snoozed_states(self):
        status = SOURCE.split("function smeAssistantStatus()", 1)[1].split("function smeAssistantTaskVisible", 1)[0]
        self.assertIn("item.status==='pending'&&!item.seenAt&&(!item.snoozedUntil||new Date(item.snoozedUntil).getTime()<=Date.now())", status)
        self.assertIn("smeAssistantSetAlertState(key,'pending','',true)", SOURCE)
        self.assertIn("seenAt:markSeen||status==='reviewed'", SOURCE)
        self.assertNotIn("espera repuestos y no tiene un pedido vinculado detectable'));", status)

    def test_waiting_parts_alert_is_a_permission_scoped_observation_and_can_be_explained(self):
        review = SOURCE.split("function smeAssistantReviewRecords()", 1)[1].split("function smeAssistantSyncObservations()", 1)[0]
        self.assertIn("smeAssistantCan('trabajos','view')&&smeAssistantCan('pedidosRepuestos','view')", review)
        self.assertIn("work_parts_order_missing", review)
        self.assertIn("smeAssistantAppendAlertText", SOURCE)
        self.assertIn("La OT '+number+' está marcada como", SOURCE)
        self.assertIn("if(asksAlertHelp&&smeAssistantCurrentAlertContext)", SOURCE)

    def test_implicit_followups_stay_within_the_active_module(self):
        resolver = SOURCE.split("function smeAssistantResolveFollowUp", 1)[1].split("function smeAssistantNavigate", 1)[0]
        self.assertIn("'Órdenes de trabajo':'work'", resolver)
        self.assertIn("'Presupuestos':'budget'", resolver)
        self.assertIn("'Clientes':'client'", resolver)
        self.assertIn("'Vehículos':'vehicle'", resolver)
        self.assertIn("if(!pageFocus||!candidates.length)return {ambiguous:true", resolver)

    def test_implicit_followups_do_not_mix_work_orders_and_budgets(self):
        resolver = SOURCE.split("function smeAssistantResolveFollowUp", 1)[1].split("function smeAssistantNavigate", 1)[0]
        self.assertIn("La referencia implícita queda limitada al módulo activo", resolver)
        self.assertNotIn("if(context.work)candidates.push", resolver)
        self.assertNotIn("if(context.budget)candidates.push", resolver)


    def test_assistant_review_expands_to_formal_budgets_receptions_and_parts(self):
        review = SOURCE.split("function smeAssistantReviewRecords()", 1)[1].split("function smeAssistantSyncObservations()", 1)[0]
        for permission in ("presupuestos", "recepciones", "pedidosRepuestos"):
            self.assertIn("smeAssistantCan('" + permission + "','view')", review)
        for rule in (
            "budget_client_missing", "budget_vehicle_missing", "budget_work_missing",
            "budget_work_client_mismatch", "budget_work_vehicle_mismatch",
            "reception_client_missing", "reception_vehicle_missing", "reception_work_missing",
            "reception_owner_mismatch", "parts_client_missing", "parts_vehicle_missing",
            "parts_work_missing", "parts_work_client_mismatch", "parts_work_vehicle_mismatch"
        ):
            self.assertIn(rule, review)
        self.assertIn("q.tipo!=='Orientativo'", review)
        self.assertIn("p.tipo!=='taller'", review)

    def test_assistant_observation_review_does_not_flag_unlinked_orientative_and_workshop_restock_records(self):
        review = SOURCE.split("function smeAssistantReviewRecords()", 1)[1].split("function smeAssistantSyncObservations()", 1)[0]
        self.assertIn("filter(q=>q&&q.tipo!=='Orientativo')", review)
        self.assertIn("filter(p=>p&&p.tipo!=='taller')", review)
        self.assertIn("if(clientId&&!client)", review)
        self.assertIn("if(vehicleId&&!vehicle)", review)


    def test_assistant_intent_regexes_use_real_word_boundaries(self):
        help_request = SOURCE.split("function smeAssistantModuleHelpRequest", 1)[1].split("let smeAssistantMessages", 1)[0]
        followup = SOURCE.split("function smeAssistantResolveFollowUp", 1)[1].split("function smeAssistantNavigate", 1)[0]
        self.assertIn(r"/\b", help_request)
        self.assertNotIn(r"/\\b", help_request)
        self.assertIn(r"/\b", followup)
        self.assertNotIn(r"/\\b", followup)
        self.assertNotIn(r"\\s", followup)



    def test_reception_and_diagnosis_guides_describe_verified_workflows_and_recovery(self):
        guide = SOURCE.split("const SME_ASSISTANT_MODULE_GUIDE", 1)[1].split("function smeAssistantExplainModule", 1)[0]
        for field in ("workflow:", "required:", "validations:", "recovery:"):
            self.assertIn(field, guide)
        for detail in (
            "hasta tres fotografías", "mismo cliente y vehículo",
            "firma dibujada o imagen de firma", "testigos encendidos",
            "resumen de anomalías", "el cambio se revierte"
        ):
            self.assertIn(detail, guide)
        explain = SOURCE.split("function smeAssistantExplainModule", 1)[1].split("function smeAssistantModuleHelpRequest", 1)[0]
        for section in ("Cómo se realiza el procedimiento:", "Datos necesarios:",
                        "Validaciones que realiza SME:", "Si aparece un inconveniente:"):
            self.assertIn(section, explain)


    def test_assistant_guides_cover_budget_task_notice_and_parts_workflows(self):
        guide = SOURCE.split("const SME_ASSISTANT_MODULE_GUIDE", 1)[1].split("function smeAssistantExplainModule", 1)[0]
        modules = ("presupuestos:", "tareas:", "avisos:", "pedidosRepuestos:")
        for module in modules:
            self.assertIn(module, guide)
        for field in ("workflow:", "required:", "validations:", "recovery:"):
            self.assertGreaterEqual(guide.count(field), 6)
        for detail in (
            "precio único", "borrador conversacional es temporal",
            "Pendiente de aceptación", "Pendiente de revisión",
            "administrador principal", "esperar un repuesto",
            "Reposición del taller", "Comprado", "Recibido",
            "no lleva cliente, vehículo ni OT"
        ):
            self.assertIn(detail, guide)



    def test_assistant_guides_cover_customer_vehicle_and_work_order_data_rules(self):
        guide = SOURCE.split("const SME_ASSISTANT_MODULE_GUIDE", 1)[1].split("function smeAssistantExplainModule", 1)[0]
        for module in ("clientes:", "vehiculos:", "trabajos:"):
            self.assertIn(module, guide)
        for detail in (
            "El nombre es obligatorio", "La patente es obligatoria",
            "el propietario puede quedar sin asignar",
            "se requiere vehículo y cliente",
            "SME asigna el número de orden automáticamente",
            "En diagnóstico", "Esperando repuesto", "En reparación",
            "Un vehículo vinculado", "Un cliente vinculado"
        ):
            self.assertIn(detail, guide)



    def test_assistant_can_review_related_workflow_records_without_mutating_them(self):
        analyzer = SOURCE.split("function smeAssistantAnalyzeCurrentWorkflow", 1)[1].split("function smeAssistantHandleLocalIntent", 1)[0]
        for relation in ("trabajoId", "vehiculoId", "clienteId"):
            self.assertIn(relation, analyzer)
        for collection in ("presupuestos", "recepciones", "pedidosRepuestos"):
            self.assertIn("db." + collection, analyzer)
        self.assertIn("smeAssistantReviewRecords()", analyzer)
        self.assertIn("const asksWorkflowReview=", SOURCE)
        self.assertIn("No modifiqué ningún registro.", SOURCE)
        self.assertNotIn("dbSave(", analyzer)
        self.assertNotIn("db[", analyzer)



    def test_assistant_understands_accents_punctuation_and_near_match_terms(self):
        self.assertIn("normalizeSearch(String(value||''))", SOURCE)
        self.assertIn("function smeAssistantTokenSimilarity", SOURCE)
        self.assertIn("function smeAssistantMeaningfulTokens", SOURCE)
        self.assertIn("SME_ASSISTANT_STOP_WORDS", SOURCE)
        self.assertIn("function smeAssistantMatchScore", SOURCE)
        self.assertIn("const coverage=strong/query.length", SOURCE)
        self.assertIn("smeAssistantExpandTokens(query)", SOURCE)
        self.assertIn("smeAssistantMatchScore(query,searchable)", SOURCE)
        self.assertIn("matched.length>0", SOURCE)

    def test_assistant_similarity_ignores_common_question_words_before_scoring(self):
        tokens = SOURCE.split("function smeAssistantMeaningfulTokens", 1)[1].split("function smeAssistantMatchScore", 1)[0]
        self.assertIn("!SME_ASSISTANT_STOP_WORDS.has(token)", tokens)
        self.assertIn("'como'", SOURCE)
        self.assertIn("'necesito'", SOURCE)
        self.assertIn("const coverage=strong/query.length", SOURCE)

    def test_assistant_understands_spanish_word_forms_and_common_synonyms(self):
        self.assertIn("function smeAssistantStemSpanish", SOURCE)
        self.assertIn("function smeAssistantExpandTokens", SOURCE)
        self.assertIn("SME_ASSISTANT_SYNONYM_GROUPS", SOURCE)
        self.assertIn("['solucion','resolver','arreglar','corregir','reparar','remediar']", SOURCE)
        self.assertIn("['repuesto','pieza','recambio','autoparte']", SOURCE)
        self.assertIn("['pedido','solicitud','orden','encargo']", SOURCE)
        self.assertIn("smeAssistantExpandTokens(query)", SOURCE)

    def test_assistant_supports_friendly_small_talk_without_forcing_work_questions(self):
        handler = SOURCE.split("function smeAssistantHandleFriendlyConversation", 1)[1].split("function smeAssistantHandleLocalIntent", 1)[0]
        self.assertIn("buenas tardes", handler)
        self.assertIn("nos vemos", handler)
        self.assertIn("dia lindo", handler)
        self.assertIn("se espera frio", handler)
        self.assertIn("No tengo un pronóstico meteorológico actualizado", handler)
        self.assertIn("donde queda sme", handler)
        self.assertIn("Comodoro Rivadavia, Chubut, Argentina", handler)
        self.assertIn("if(smeAssistantHandleFriendlyConversation(raw,query))return", SOURCE)
        classifier = SOURCE.split("function smeAssistantClassifyIntent(raw)", 1)[1].split("function smeAssistantBuildReasoningRequest", 1)[0]
        self.assertIn("intent:'greeting'", classifier)
        self.assertIn(" como estas", classifier)
        self.assertIn("timeZone:'America/Argentina/Buenos_Aires'", handler)
        self.assertIn("new Intl.DateTimeFormat", handler)

    def test_assistant_answers_basic_arithmetic_without_eval(self):
        handler = SOURCE.split("function smeAssistantHandleFriendlyConversation", 1)[1].split("function smeAssistantHandleLocalIntent", 1)[0]
        self.assertIn("const math=String(raw||'').trim()", handler)
        self.assertIn("No se puede dividir por cero", handler)
        self.assertNotIn("eval(", handler)

    def test_assistant_open_ended_fallback_stays_concise_and_uses_similar_knowledge(self):
        self.assertIn("const likelyKnowledge=smeAssistantRelevantKnowledge(raw)", SOURCE)
        self.assertIn("Puedo ayudarte con eso. ¿Me das un dato más para ubicarlo?", SOURCE)
        self.assertIn(".slice(0,650)", SOURCE)

    def test_workflow_review_intent_uses_word_boundaries_not_literal_slashes(self):
        handler = SOURCE.split("function smeAssistantHandleLocalIntent", 1)[1].split("function smeAssistant", 1)[0]
        self.assertIn(r"/\b(revisa|revisame", handler)
        self.assertNotIn(r"/\\b(revisa|revisame", handler)



    def test_reply_enters_local_orchestrator_before_dispatch(self):
        self.assertIn("async function smeAssistantOrchestrate(raw)", SOURCE)
        reply = SOURCE.split("function smeAssistantReply(raw)", 1)[1].split("function smeAssistantAnalyzeCurrentWorkflow", 1)[0]
        self.assertIn("return smeAssistantOrchestrate(raw)", reply)
        orchestrator = SOURCE.split("function smeAssistantOrchestrate(raw)", 1)[1].split("function smeAssistantReply(raw)", 1)[0]
        self.assertIn("smeAssistantClassifyIntent(raw)", orchestrator)
        self.assertIn("smeAssistantLastDecision={...decision,at:new Date().toISOString(),provider:SME_ASSISTANT_REASONING_PROVIDER.id}", orchestrator)
        self.assertIn("return smeAssistantHandleLocalIntent(raw)", orchestrator)
        self.assertIn("if(decision.requiresModel&&plugin)", orchestrator)
        self.assertIn("await plugin.status()", orchestrator)
        self.assertIn("await plugin.load()", orchestrator)
        self.assertIn("await plugin.generate({prompt,requestId})", orchestrator)
        self.assertIn("sme-local-qwen3", orchestrator)
        self.assertIn("proveedor nulo conserva el fallback", orchestrator)
        self.assertNotIn("fetch(", orchestrator)
        self.assertNotIn("XMLHttpRequest", orchestrator)

    def test_open_question_classification_does_not_claim_remote_model_is_connected(self):
        classifier = SOURCE.split("function smeAssistantClassifyIntent(raw)", 1)[1].split("function smeAssistantOrchestrate(raw)", 1)[0]
        self.assertIn("requiresModel:true", classifier)
        self.assertIn("fallbackReason:'no_local_rule_or_approved_knowledge'", classifier)
        self.assertIn("reasoning_provider_not_configured", SOURCE)
        self.assertIn("id:'none'", SOURCE)
        self.assertIn("isAvailable(){return false}", SOURCE)

    def test_reasoning_request_is_local_minimal_permission_scoped_and_bounded(self):
        builder = SOURCE.split("function smeAssistantBuildReasoningRequest", 1)[1].split("function smeAssistantOrchestrate", 1)[0]
        for field in ("mode:'local_only'", "approvedKnowledge:knowledge", "conversation:history",
                      "userMessage:safeText(raw,1000)", "contextTokens:3072",
                      "toolsMayBeExecuted:false", "smeAssistantCan('trabajos','view')",
                      "smeAssistantCan('vehiculos','view')", "smeAssistantCan('presupuestos','view')"):
            self.assertIn(field, builder)
        for forbidden in ("dni", "telefono", "domicilio", "password", "token"):
            self.assertNotIn("context."+forbidden, builder.lower())
        self.assertIn("slice(-8)", builder)
        self.assertIn("content:safeText(item.record.contenido,320)", builder)
        self.assertIn(".slice(0,max)", builder)
        self.assertIn("replace(/", builder)
        self.assertIn("u0000", builder)
        self.assertIn("u007f", builder)

    def test_reasoning_provider_is_explicitly_null_and_cannot_transmit_data(self):
        provider = SOURCE.split("const SME_ASSISTANT_REASONING_PROVIDER=", 1)[1].split("function smeAssistantOrchestrate", 1)[0]
        self.assertIn("id:'none'", provider)
        self.assertIn("isAvailable(){return false}", provider)
        self.assertIn("reasoning_provider_not_configured", provider)
        self.assertIn("provider:SME_ASSISTANT_REASONING_PROVIDER.id", SOURCE)
        self.assertIn("if(decision.requiresModel&&plugin)", SOURCE)
        self.assertIn("return smeAssistantHandleLocalIntent(raw)", SOURCE)
        self.assertNotIn("fetch(", provider)
        self.assertNotIn("XMLHttpRequest", provider)

if __name__ == "__main__":
    unittest.main(verbosity=2)

    def test_contextual_alert_targets_cover_existing_observation_modules(self):
        resolver = SOURCE.split("function smeAssistantFindAlertTarget", 1)[1].split("function smeAssistantAppendAlertText", 1)[0]
        for category in ("trabajos", "presupuestos", "recepciones", "pedidosRepuestos"):
            self.assertIn(category + ":", resolver)
        self.assertIn("smeAssistantCan(item.category,'view')", resolver)
        self.assertIn("item.status!=='resolved'", resolver)
        self.assertIn("item.title", resolver)

    def test_contextual_alert_opening_uses_the_matching_module_record(self):
        opener = SOURCE.split("function smeAssistantOpenAlertTarget", 1)[1].split("function smeAssistantShowAlertMenu", 1)[0]
        for category in ("trabajos", "presupuestos", "recepciones", "pedidosRepuestos"):
            self.assertIn(category + ":", opener)
        self.assertIn("smeAssistantCurrentAlertContext=", opener)
        self.assertIn("smeAssistantNavigate(target.category,'view')", opener)
        self.assertIn("if(!target||!smeAssistantCan(target.category,'view'))return false", opener)

    def test_contextual_alert_links_are_created_from_the_observation_title(self):
        renderer = SOURCE.split("function smeAssistantAppendAlertText", 1)[1].split("function smeAssistantAppendWelcome", 1)[0]
        self.assertIn("smeAssistantFindAlertTarget(raw)", renderer)
        self.assertIn("observation.title", renderer)
        self.assertIn("sme-assistant-inline-ref", renderer)

    def test_task_and_notice_alerts_become_contextual_observations(self):
        review = SOURCE.split("function smeAssistantReviewRecords()", 1)[1].split("function smeAssistantSyncObservations()", 1)[0]
        for category in ("tareas", "avisos"):
            self.assertIn("smeAssistantCan('" + category + "','view')", review)
        for rule in ("task_blocked", "task_overdue", "task_priority", "notice_priority"):
            self.assertIn(rule, review)
        self.assertIn("smeAssistantTaskVisible", review)

    def test_contextual_navigation_supports_tasks_and_internal_notices(self):
        resolver = SOURCE.split("function smeAssistantFindAlertTarget", 1)[1].split("function smeAssistantAppendAlertText", 1)[0]
        opener = SOURCE.split("function smeAssistantOpenAlertTarget", 1)[1].split("function smeAssistantShowAlertMenu", 1)[0]
        for category in ("tareas", "avisos"):
            self.assertIn(category + ":", resolver)
            self.assertIn(category + ":", opener)
        self.assertIn("data-assistant-record-id", SOURCE)
        self.assertIn("sme-assistant-target-highlight", SOURCE)

    def test_task_and_notice_observations_replace_legacy_duplicate_alert_text(self):
        status = SOURCE.split("function smeAssistantStatus()", 1)[1].split("function smeAssistantTaskVisible", 1)[0]
        self.assertNotIn("Tarea bloqueada:", status)
        self.assertNotIn("Tarea vencida:", status)
        self.assertNotIn("Aviso prioritario:", status)
