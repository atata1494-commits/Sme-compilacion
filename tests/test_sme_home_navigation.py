"""Pruebas de regresión para el Inicio y la navegación de SME."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"


class SmeHomeNavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = INDEX.read_text(encoding="utf-8")

    def test_fixed_navigation_uses_five_logical_sections(self):
        self.assertIn('data-page="registros"', self.html)
        self.assertIn('data-page="taller"', self.html)
        self.assertIn('data-page="gestion"', self.html)
        self.assertIn('data-page="mas"', self.html)
        self.assertIn('</span>Registros</button>', self.html)
        self.assertIn('</span>Taller</button>', self.html)
        self.assertIn('</span>Gestión</button>', self.html)
        self.assertIn('</span>Más</button>', self.html)
        nav = self.html[self.html.index('<nav id="nav"'):self.html.index('</nav>', self.html.index('<nav id="nav"'))]
        self.assertEqual(nav.count('data-page='), 5)

    def test_records_workshop_and_management_have_separate_hubs(self):
        for hub in ("Registros", "Taller", "Gestión"):
            self.assertIn("smeRenderHubPage('" + hub + "'", self.html)
        self.assertIn("if(key==='registros')return ['clientes','vehiculos','trabajos'].some", self.html)
        self.assertIn("if(key==='taller')return ['pedidosRepuestos','recepciones','diagnosticos','asistencias','terceros','tareas','avisos','gastos'].some", self.html)
        self.assertIn("function smeRenderHubPage", self.html)

    def test_quick_parts_request_is_available_from_workshop_and_persisted(self):
        self.assertIn("pedidosRepuestos:'taller'", self.html)
        self.assertIn("Pedidos de repuestos", self.html)
        self.assertIn("function smeRepuestosQuickPage(view='pedidos')", self.html)
        self.assertIn("function smeRepuestosHubPage()", self.html)
        self.assertIn("repuestosHub", self.html)
        self.assertIn("repuestosPedidos", self.html)
        self.assertIn("repuestosReposicion", self.html)
        self.assertIn("repuestosListas", self.html)
        self.assertIn("Reposición del taller", self.html)
        self.assertIn("Listas guardadas", self.html)
        self.assertIn("data-parts-share", self.html)
        self.assertIn("pedidosRepuestos:'partsRequest'", self.html)
        self.assertIn("partsRequest:'<path", self.html)
        self.assertIn("function smeEnsurePartsStyles()", self.html)
        self.assertIn(".parts-edit-row{display:grid", self.html)
        self.assertIn("smeWorkshopRestockForm", self.html)
        self.assertIn("data-parts-priority", self.html)
        self.assertIn("data-parts-state", self.html)
        self.assertIn("data-parts-edit", self.html)
        self.assertIn("smeWorkshopRestockForm", self.html)
        self.assertIn("Reposiciones del taller guardadas", self.html)
        self.assertIn("data-parts-share", self.html)
        self.assertIn("data-parts-close", self.html)
        self.assertIn("else if(page==='pedidosRepuestos') smeRepuestosQuickPage();", self.html)
        self.assertIn("'pedidosRepuestos','recepciones'", self.html)

    def test_new_management_is_a_contextual_dropdown_in_the_section_heading(self):
        self.assertIn("function smeRenderManagementDock()", self.html)
        self.assertIn("const workflowPages=['clientes','vehiculos','recepciones','trabajos','presupuestos'];", self.html)
        self.assertIn("smeAuthenticated&&smeCurrentUser&&workflowPages.includes(page)", self.html)
        self.assertIn(".sme-management-heading-row{display:flex", self.html)
        self.assertIn("heading.closest('.sme-management-heading-row')", self.html)
        self.assertIn("row.appendChild(heading)", self.html)
        self.assertIn("row.appendChild(dock)", self.html)
        self.assertIn("position:relative;display:block;flex:0 0 auto", self.html)
        self.assertIn("top:calc(100% + 6px)", self.html)
        self.assertIn("menu.hidden=!smeManagementDockOpen;", self.html)
        self.assertIn("smeManagementDockOpen=!smeManagementDockOpen;", self.html)
        self.assertIn("smeManagementDockOpen=false;smeRenderManagementDock()", self.html)
        self.assertIn("smeRenderManagementDock();", self.html)
        self.assertIn("Nueva gestión", self.html)
        for label in ("Clientes","Vehículos","Recepción","Órdenes de trabajo","Presupuestos"):
            self.assertIn(label, self.html)
        self.assertNotIn("#smeManagementDock{position:fixed", self.html)
        self.assertNotIn("id=\"smeManagementDock\" aria-label=\"Atajos de nueva gestión\"", self.html)
        self.assertIn("#smeManagementMenu[hidden]{display:none!important}", self.html)
        self.assertIn("#smeAuthOverlay{position:fixed;inset:0;z-index:13000;", self.html)

    def test_dashboard_is_asymmetric_and_can_leave_space_empty(self):
        self.assertIn("home-layout", self.html)
        self.assertIn("home-feature", self.html)
        self.assertIn(",feature=", self.html)
        self.assertIn("metrics.length?", self.html)

    def test_dashboard_respects_task_and_attendance_permissions_and_shows_global_notices(self):
        self.assertIn("smeCan('tareas','view')", self.html)
        self.assertIn("smeCan('asistencias','view')", self.html)
        self.assertIn("if(key==='avisos'&&action!=='edit')return true;", self.html)
        self.assertIn("const notices=(db.avisos||[]).filter", self.html)

    def test_operational_assistant_is_local_permission_aware_and_contextual(self):
        self.assertIn('id="smeAssistantLauncher"', self.html)
        self.assertIn('id="smeAssistantPanel"', self.html)
        self.assertIn("const SME_ASSISTANT_MODULES=[", self.html)
        self.assertIn("function smeAssistantStatus()", self.html)
        self.assertIn("function smeAssistantReply(raw)", self.html)
        self.assertIn("function smeAssistantNavigate(key,action='view')", self.html)
        self.assertIn("smeAssistantCan(module.key,'edit')", self.html)
        self.assertIn("no hago cambios delicados a escondidas", self.html)
        self.assertIn("No soy IA ni invento datos", self.html)
        self.assertIn("smeAssistantInit();", self.html)
        self.assertIn("smeShowContextHelp()", self.html)

    def test_assistant_prepares_budget_draft_without_saving_and_respects_permissions(self):
        self.assertIn("function smeAssistantPrepareBudgetDraft(raw)", self.html)
        self.assertIn("smeAssistantCan('presupuestos','edit')", self.html)
        self.assertIn("Abrir y corregir borrador", self.html)
        self.assertIn("smePendingAssistantBudgetDraft=draftButton._assistantDraft", self.html)
        self.assertIn("assistantDraft:smePendingAssistantBudgetDraft", self.html)
        self.assertIn("clearAssistantDraft:()=>{smePendingAssistantBudgetDraft=null}", self.html)
        self.assertIn("Importe: pendiente; no voy a inventar precios.", self.html)

    def test_assistant_keeps_budget_draft_context_for_follow_up_without_saving(self):
        self.assertIn("let smeAssistantConversationDraft=null;", self.html)
        self.assertIn("function smeAssistantUpdateBudgetDraft(raw)", self.html)
        self.assertIn("if(smeAssistantConversationDraft&&smeAssistantUpdateBudgetDraft(raw))return;", self.html)
        self.assertIn("discardAssistantDraft:true", self.html)
        self.assertIn("Borrador temporal descartado. No se guardó ningún presupuesto.", self.html)
        self.assertIn("cliente es", self.html)
        self.assertIn("repuestos/materiales", self.html)

    def test_assistant_uses_formal_cordial_and_non_complacent_communication_policy(self):
        self.assertIn("const SME_ASSISTANT_COMMUNICATION_POLICY=Object.freeze(", self.html)
        self.assertIn("tone:'formal-cordial'", self.html)
        self.assertIn("Mantener un trato respetuoso, sereno y profesional.", self.html)
        self.assertIn("Ser amable sin adular ni aprobar automáticamente las propuestas.", self.html)
        self.assertIn("Expresar desacuerdos con claridad y fundamentos, sin descalificar.", self.html)
        self.assertIn("Indique qué ocurrió, qué equipo está involucrado y qué medidas se tomaron.", self.html)
        self.assertNotIn("Contame qué ocurrió", self.html)

    def test_assistant_only_exposes_approved_operational_knowledge_with_provenance(self):
        self.assertIn("function smeAssistantApprovedKnowledge()", self.html)
        self.assertIn("status!=='aprobado'||!approvedBy||!approvedAt||!content", self.html)
        self.assertIn("Los principios fundamentales y las reglas de permisos no se administran como conocimiento editable.", self.html)
        self.assertIn("['principios fundamentales','politica central','permisos','seguridad no negociable']", self.html)
        self.assertIn("return records.filter(record=>", self.html)

    def test_assistant_has_non_overridable_safety_policy_and_refuses_unsafe_reassurance(self):
        self.assertIn("const SME_ASSISTANT_CORE_POLICY=Object.freeze(", self.html)
        self.assertIn("function smeAssistantSafetyReview(query)", self.html)
        self.assertIn("La seguridad de las personas prevalece sobre la rapidez, el costo y la complacencia.", self.html)
        self.assertIn("const safetyReview=smeAssistantSafetyReview(query);if(safetyReview){smeAssistantAppend(safetyReview);smeAssistantSetState('alert');return;}", self.html)
        self.assertIn("No voy a darte un visto bueno por compromiso.", self.html)
        self.assertIn("mantené a menores y personas vulnerables fuera del área de trabajo", self.html)
        self.assertIn("No aprobar ni normalizar una condición insegura para agradar al usuario.", self.html)

    def test_assistant_supports_voice_dictation_without_auto_submitting(self):
        self.assertIn('id="smeAssistantMic"', self.html)
        self.assertIn('function smeAssistantStartVoice()', self.html)
        self.assertIn("window.SpeechRecognition||window.webkitSpeechRecognition", self.html)
        self.assertIn("recognition.lang='es-AR'", self.html)
        self.assertIn("Dictado listo. Revisá o corregí el texto", self.html)
        self.assertIn("usá el micrófono del teclado de Android", self.html)
        self.assertIn("smeAssistantStopVoice();smeAssistantVoiceMessage('');", self.html)
        self.assertIn("let smeAssistantVoiceStatusTimer=null;", self.html)
        self.assertIn("startsWith('Te escucho')", self.html)
        self.assertIn("smeAssistantVoiceStatusTimer=setTimeout", self.html)
        self.assertIn("getElementById('smeAssistantInput')?.addEventListener('input',event=>{smeAssistantVoiceMessage('');if(String(event.target.value||'').trim()){if(smeAssistantIdleMode()==='attentive')smeAssistantRecordActivity();else smeAssistantCompanionWriting()}else smeAssistantCompanionPlanRest()})", self.html)
        self.assertIn("let baselineViewportHeight=window.innerHeight;", self.html)
        self.assertIn("const viewportReduced=vv?viewportHeight<baselineViewportHeight*.85:window.innerHeight<baselineViewportHeight*.85", self.html)
        self.assertIn("keyboardFocusPendingUntil=Date.now()+900", self.html)
        self.assertIn("--sme-assistant-visible-height", self.html)
        self.assertIn("--sme-assistant-keyboard-inset", self.html)
        self.assertIn("body.sme-keyboard-open #smeAssistantPanel", self.html)
        self.assertIn('id="smeAssistantVoiceHelpToggle"', self.html)
        self.assertIn('id="smeAssistantVoiceHelp"', self.html)
        self.assertIn("function smeAssistantVoiceHelpFor(message)", self.html)
        self.assertIn("Aplicaciones → SME → Permisos → Micrófono", self.html)
        self.assertIn("toggle.hidden=!instructions", self.html)
        self.assertIn("if(opening&&smeAssistantVoiceStatusTimer)", self.html)

    def test_assistant_launcher_is_compact_and_shows_attention_badge(self):
        self.assertIn('id="smeAssistantBadge"', self.html)
        self.assertIn('function smeAssistantRefreshIndicator()', self.html)
        self.assertIn("smeAssistantRefreshIndicator();", self.html)
        self.assertIn("#smeAssistantBadge[hidden]{display:none}", self.html)
        self.assertIn('aria-label="Abrir Asistente SME"', self.html)
        self.assertIn("launcher.hidden=!authenticated||minimized;", self.html)
        self.assertIn("if(!authenticated){badge.hidden=true;restoreBadge.hidden=true;if(panel)panel.hidden=true;return}", self.html)
        self.assertIn("if(assistantLauncher)assistantLauncher.hidden=true;", self.html)
        self.assertIn("#smeAssistantLauncher[hidden]{display:none!important}", self.html)
        self.assertIn("#smeAssistantLauncher{position:fixed;", self.html)
        self.assertIn("#smeAssistantRestore{position:relative}", self.html)
        self.assertNotIn("#smeAssistantLauncher,#smeAssistantRestore{position:relative}", self.html)

    def test_assistant_generates_structured_work_and_spare_parts_lists(self):
        self.assertIn("function smeAssistantBuildLists(kind='both')", self.html)
        self.assertIn("function smeAssistantPartsItems(record)", self.html)
        self.assertIn("function smeAssistantOpenWork(work)", self.html)
        self.assertIn("LISTA DE REPUESTOS", self.html)
        self.assertIn("TRABAJOS A REALIZAR", self.html)
        self.assertIn("URGENTES", self.html)
        self.assertIn("CONTROLES PARA REVISAR", self.html)
        self.assertIn("No hay repuestos pendientes registrados", self.html)
        self.assertIn("smeAssistantCopyText", self.html)
        self.assertIn("data-assistant-copy", self.html)
        self.assertIn("lista de repuestos", self.html)
        self.assertIn("plan de trabajo", self.html)
        self.assertIn("smeAssistantCan('pedidosRepuestos')", self.html)

    def test_assistant_launcher_supports_reliable_long_press_drag_and_haptic_feedback(self):
        self.assertIn("const holdDuration=450;", self.html)
        self.assertIn("try{launcher.setPointerCapture(event.pointerId)}catch(_){}", self.html)
        self.assertIn("holdTimer=setTimeout(()=>{holdTimer=null;signalDragReady()},holdDuration);", self.html)
        self.assertIn("if(!holdStarted)return;", self.html)
        self.assertIn("launcher.classList.add('sme-assistant-drag-ready','sme-assistant-dragging')", self.html)
        self.assertIn('#smeAssistantLauncher.sme-assistant-drag-ready::after', self.html)
        self.assertIn('inset:-14px', self.html)
        self.assertIn("requestAnimationFrame(()=>{", self.html)
        self.assertIn("navigator.vibrate(25)", self.html)
        self.assertIn("launcher.addEventListener('contextmenu',event=>event.preventDefault())", self.html)
        self.assertIn("window.Capacitor?.Plugins?.Haptics?.impact", self.html)
        self.assertIn("touch-action:none", self.html)
        self.assertIn("Math.hypot(event.clientX-startX,event.clientY-startY)>22", self.html)
        self.assertIn("holdStarted=true;dragging=true;", self.html)
        self.assertIn("launcher.classList.add('sme-assistant-drag-ready','sme-assistant-dragging')", self.html)
        self.assertIn("if(holdStarted){suppressClick=true;if(dragging&&moved)savePosition();}", self.html)
        self.assertIn("sme_assistant_bubble_position_v1", self.html)
        self.assertIn("if(!launcher.isConnected||launcher.hidden||launcher.classList.contains('is-minimized'))return;", self.html)
        self.assertIn("if(rect.width<1||rect.height<1)return;", self.html)
        self.assertIn("launcher.hidden||launcher.classList.contains('is-minimized')", self.html)
        self.assertIn("localStorage.removeItem(positionKey)", self.html)

    def test_assistant_can_be_minimized_and_restored_under_help_button(self):
        self.assertIn('id="smeAssistantRestore"', self.html)
        self.assertIn('id="smeAssistantMinimize"', self.html)
        self.assertIn(".sme-header-actions{margin-left:auto", self.html)
        self.assertIn("#smeAssistantRestore[hidden]{display:none!important}", self.html)
        self.assertIn("sme_assistant_minimized_v1", self.html)
        self.assertIn("function smeAssistantIsMinimized()", self.html)
        self.assertIn("function smeAssistantSetMinimized(minimized)", self.html)
        self.assertIn("smeAssistantRefreshIndicator();", self.html.split("function smeAssistantSetMinimized(minimized)", 1)[1].split("function smeAssistantRefreshIndicator()", 1)[0])
        self.assertIn("restore.hidden=!authenticated||!minimized;", self.html)
        self.assertIn("smeAssistantRestore')?.addEventListener('click',()=>smeAssistantSetMinimized(false))", self.html)
        self.assertIn("smeAssistantMinimize')?.addEventListener('click',()=>smeAssistantSetMinimized(true))", self.html)
        self.assertIn("if(minimized&&panel&&!panel.hidden)", self.html)

    def test_assistant_task_summary_respects_existing_task_visibility(self):
        self.assertIn("function smeAssistantTaskVisible(t)", self.html)
        self.assertIn("smeCurrentUser.isPrimary", self.html)
        self.assertIn("t.creadaPorUsuarioId", self.html)
        self.assertIn("t.responsableUsuarioId", self.html)
        self.assertIn("function smeAssistantStatus()", self.html)
        self.assertIn("Tarea bloqueada:", self.html)
        self.assertIn("Aviso prioritario:", self.html)

    def test_help_and_one_time_welcome_exist(self):
        self.assertIn('id="smeHelpButton"', self.html)
        self.assertIn("function smeShowContextHelp()", self.html)
        self.assertIn("function smeShowWelcomeIfNeeded()", self.html)
        self.assertIn("sme_welcome_state_v3_", self.html)
        self.assertIn("function smeShowWelcomeTourStep(step)", self.html)
        self.assertIn("function smeBuildVisualTour()", self.html)
        self.assertIn("const candidates=[", self.html)
        self.assertIn("].filter(item=>smeCan(item.key,'view'));", self.html)
        self.assertIn("if(steps.length>=4)break;", self.html)
        self.assertIn("key:'mas',page:'mas',title:'Más: permisos y respaldos'", self.html)
        self.assertIn("page:'taller'", self.html)
        self.assertIn("page:'gestion'", self.html)
        self.assertIn("return steps.slice(0,5)", self.html)
        self.assertIn("const workAccess=smeCan('trabajos','view')", self.html)
        self.assertIn("title:'Inicio: lo principal del día'", self.html)

        self.assertIn("sme-tour-spotlight", self.html)
        # El recorrido ofrece controles explícitos y también conserva los gestos táctiles.
        self.assertIn("sme-tour-hint", self.html)
        self.assertIn("sme-tour-controls", self.html)
        self.assertIn("data-tour-next", self.html)
        self.assertIn("data-tour-prev", self.html)
        self.assertIn("data-tour-exit", self.html)
        self.assertIn("touchstart", self.html)
        self.assertIn("touchend", self.html)
        self.assertIn("smeShowWelcomeTourStep(smeVisualTourIndex+1)", self.html)
        self.assertIn("smeShowWelcomeTourStep(smeVisualTourIndex-1)", self.html)
        # La compactación existe solo durante el recorrido y se revierte al cerrarlo.
        self.assertIn("document.body.classList.add('sme-tour-layout')", self.html)
        self.assertIn("document.body.classList.remove('sme-tour-layout')", self.html)
        self.assertIn("smeCan(key,'view')", self.html)
        self.assertIn("smeCloseVisualTour()", self.html)
        self.assertIn("function smeSkipWelcome()", self.html)
        self.assertIn("Number(state.skippedAt)||1)+2", self.html)
        self.assertIn("reminderShown", self.html)
        self.assertIn("Omitir por ahora", self.html)

    def test_fifth_entry_and_help_open_a_complete_spotlight_tour(self):
        self.assertIn("function smeBuildDetailedTourSteps()", self.html)
        for key in ("inicio", "registros", "clientes", "vehiculos", "trabajos", "taller", "repuestosHub", "recepciones", "diagnosticos", "tareas", "asistencias", "avisos", "terceros", "gastos", "gestion", "presupuestos", "tiempos", "caja", "cuentas", "agenda", "mas", "usuarios", "respaldos", "conflictos", "conocimientos", "ayuda", "asistente"):
            self.assertIn("key:'" + key + "'", self.html)
        self.assertIn("smeVisualTourMode==='detailed'", self.html)
        self.assertIn("smeStartDetailedTour();", self.html)
        self.assertIn("state.loginCount<5||state.prompted", self.html)
        self.assertIn("sme-tour-controls", self.html)
        self.assertIn("smeVisualTourMode==='detailed'?[s.title,s.text]", self.html)
        self.assertIn("smeCanBackup('view')", self.html)
        self.assertIn("migratedFromV1", self.html)
        self.assertIn("smeAssistantIsPrimaryOwner()", self.html)

    def test_visual_tour_descriptions_do_not_overlap_spotlights_or_each_other(self):
        self.assertIn("const targetBoxes=targets.map(t=>", self.html)
        self.assertIn("const nav=document.querySelector('#nav')", self.html)
        self.assertIn("targetBoxes.some(t=>intersects(box,t,14))", self.html)
        self.assertIn("placed.some(p=>intersects(box,p,8))", self.html)
        self.assertIn("const findPosition=()=>", self.html)
        self.assertIn("if(chosen){", self.html)
        self.assertIn("note.remove()", self.html)

    def test_related_records_can_be_opened_from_record_cards(self):
        self.assertIn("function smeRelatedButtons(key,o)", self.html)
        self.assertIn("data-related-target", self.html)
        self.assertIn("function smeRelatedMatches(key,o,f)", self.html)

    def test_new_users_get_editable_recommended_permission_profiles(self):
        self.assertIn("function smeRecommendedPermissions(area,jobTitle)", self.html)
        self.assertIn("function smeApplyRecommendedPermissions(form)", self.html)
        self.assertIn("podés cambiar cada permiso antes de guardar", self.html)

    def test_user_name_and_surname_are_separate_fields(self):
        self.assertIn('id="smeUserFirstName" name="firstName"', self.html)
        self.assertIn('id="smeUserLastName" name="lastName"', self.html)
        self.assertIn("username,firstName,lastName,name,dni,phone,area,jobTitle", self.html)
        self.assertIn("function smeUserNameParts(user)", self.html)

    def test_user_confirmation_uses_sme_styled_preview_not_native_confirm(self):
        self.assertIn("function smeUserPreviewDialog(user,mode='view')", self.html)
        self.assertIn(".sme-review-overlay", self.html)
        self.assertIn("Confirmar y guardar", self.html)
        self.assertIn("Volver a editar", self.html)
        self.assertNotIn("confirm('Revisá el perfil de ", self.html)
        self.assertNotIn("¿Guardar estos permisos?", self.html)

    def test_registered_users_have_a_profile_preview_action(self):
        self.assertIn('data-user-view="', self.html)
        self.assertIn(">Ver perfil</button>", self.html)
        self.assertIn("if(action==='edit')smeUserPage(target.id)", self.html)

    def test_dashboard_uses_distinct_icons_for_tasks_and_active_orders(self):
        self.assertIn("listChecks:'<path", self.html)
        self.assertIn("clipboardList:'<rect", self.html)
        self.assertIn("label.startsWith('Órdenes')?'activeOrders'", self.html)
        self.assertIn("iconSvg('listChecks',22)", self.html)
        self.assertIn("tareas:'listChecks'", self.html)

    def test_quick_access_does_not_duplicate_fixed_bottom_navigation(self):
        self.assertIn("const quickChoices=[['tareas','Tareas','listChecks']", self.html)
        self.assertIn("['agenda','Agenda','calendar']", self.html)
        self.assertIn("['presupuestos','Presupuestos','receipt']", self.html)
        self.assertNotIn("quick.push('<button data-go=\"clientes\"", self.html)
        self.assertNotIn("quick.push('<button data-go=\"vehiculos\"", self.html)
        self.assertNotIn("quick.push('<button data-go=\"trabajos\"", self.html)

    def test_notice_widget_is_always_available_to_every_user(self):
        self.assertIn("if(key==='avisos'&&action!=='edit')return true;", self.html)
        self.assertIn("const notices=(db.avisos||[]).filter", self.html)
        self.assertIn("home-widget home-notices-widget", self.html)
        self.assertIn("Sin avisos nuevos.", self.html)
        self.assertIn("home-widget-empty", self.html)
        self.assertIn(".home-widget-empty{padding:7px 0!important", self.html)
        self.assertIn(".home-quick-grid button{min-height:58px", self.html)
        self.assertIn(".home-shift p{margin:5px 0 2px", self.html)
        self.assertIn("Ver todos los avisos", self.html)
        self.assertIn("const items=(db.avisos||[]).slice().sort", self.html)
        self.assertIn("noticesWidget+smeActivityWidget()+'<div class=\"home-layout\">", self.html)

    def test_notice_widget_has_a_dedicated_bell_icon(self):
        self.assertIn("bell:'<path", self.html)
        self.assertIn("iconSvg('bell',22)", self.html)

    def test_customer_and_user_icons_are_visually_distinct(self):
        self.assertIn("userRound:'<circle", self.html)
        self.assertIn("idCard:'<rect", self.html)
        self.assertIn("clientes:'userRound'", self.html)
        self.assertIn("usuarios:'users'", self.html)
        self.assertIn("value:'Dirección y Supervisión',icon:'idCard'", self.html)

    def test_safety_risk_has_a_distinct_no_risk_option_and_sme_picker(self):
        self.assertIn("['sin_riesgo','Sin riesgo de seguridad'", self.html)
        self.assertIn("smeShowChoiceDialog('Riesgo de seguridad'", self.html)
        self.assertIn("name=\"riesgoSeguridad\" value=\"sin_evaluar\"", self.html)
        self.assertNotIn('<label>Riesgo de seguridad<select name="riesgoSeguridad">', self.html)

    def test_biometric_warning_uses_sme_styled_confirmation(self):
        self.assertIn("function smeStyledConfirm(title,message)", self.html)
        self.assertIn(".sme-dialog-backdrop{", self.html)
        self.assertIn("await smeStyledConfirm('Seguridad de la huella'", self.html)
        self.assertNotIn("const personal=confirm('SEGURIDAD:", self.html)

    def test_every_user_can_view_and_punch_attendance_but_schedule_is_admin_only(self):
        self.assertIn("if(key==='asistencias')return action==='view'||!!smeCurrentUser.isPrimary;", self.html)
        self.assertIn('id="smeIn"', self.html)
        self.assertIn('id="smeBreakIn"', self.html)
        self.assertIn('id="smeBreakOut"', self.html)
        self.assertIn('id="smeOut"', self.html)
        self.assertIn("(admin?'<section class=\"panel\"><h3>Configurar horario por integrante</h3>", self.html)
        self.assertIn("if(!admin)return;const fd=new FormData(e.currentTarget)", self.html)
 

    def test_recommended_permissions_follow_minimum_access_by_role(self):
        self.assertIn("function smeRecommendedPermissions(area,jobTitle){", self.html)
        self.assertIn("set(['vehiculos','trabajos'],'view');", self.html)
        self.assertIn("set(['diagnosticos','avisos','asistencias'],'edit');", self.html)
        self.assertIn("if(isReception){", self.html)
        self.assertIn("if(isAdminArea){", self.html)
        self.assertIn("if(isCleaning){", self.html)
        self.assertIn("// Perfiles nuevos o no reconocidos comienzan sin acceso.", self.html)

    def test_task_management_is_not_recommended_for_cleaning_or_regular_mechanics(self):
        self.assertIn("set(['tareas'],'view');", self.html)
        self.assertIn("if(isWorkshopLead){", self.html)
        self.assertIn("if(isCleaning){", self.html)
        self.assertNotIn("set(['tareas'],'edit');", self.html)

    def test_native_alert_confirm_and_prompt_are_centralized_in_sme_dialogs(self):
        self.assertIn("function smeShowMessage(title,message,kind='info')", self.html)
        self.assertIn("window.alert=function(message){void smeShowMessage", self.html)
        self.assertIn("function smeStyledConfirm(title,message)", self.html)
        self.assertIn("function smeStyledPrompt(title,message,initialValue='')", self.html)
        self.assertNotIn("confirm(", self.html)
        self.assertNotIn("prompt(", self.html)
        self.assertIn("await smeStyledPrompt(", self.html)
        self.assertIn("await smeStyledConfirm(", self.html)
        self.assertIn("sme-dialog-backdrop", self.html)
        self.assertIn("sme-dialog-card", self.html)


    def test_notice_selectors_offer_discreet_optional_contextual_help(self):
        self.assertIn("function smeShowChoiceDialog(title,message,choices,selected,helpText='')", self.html)
        self.assertIn("class=\"sme-choice-help\"", self.html)
        self.assertIn("class=\"sme-help-mark\"", self.html)
        self.assertIn("class=\"sme-choice-help-text\" hidden", self.html)
        self.assertIn("data-notice-picker=\"responsableUsuarioId\"", self.html)
        self.assertIn("Es la persona que se encargará de revisar o resolver este aviso. Asignarla no significa que sea culpable.", self.html)
        self.assertIn("Clasificá el aviso según lo ocurrido:", self.html)
        self.assertIn("Si todavía no lo sabés, elegí “No estoy seguro”.", self.html)
        self.assertNotIn('<label>Responsable inicial<select name="responsableUsuarioId">', self.html)


    def test_welcome_is_checked_after_normal_authentication_and_biometric_login(self):
        self.assertIn("function smeShowWelcomeIfNeeded(){", self.html)
        self.assertIn("smeResetIdleTimer();\n   smeShowWelcomeIfNeeded();", self.html)
        self.assertIn("smeResetIdleTimer();smeShowWelcomeIfNeeded();", self.html)
        self.assertIn("sme_welcome_state_v3_", self.html)



    def test_contextual_help_covers_sensitive_and_operational_modules(self):
        start = self.html.index("function smeShowContextHelp()")
        end = self.html.index("function smeShowWelcomeIfNeeded()", start)
        help_function = self.html[start:end]
        for key in (
            "clientes", "vehiculos", "trabajos", "presupuestos", "caja",
            "cuentas", "agenda", "recepciones", "diagnosticos", "terceros",
            "tareas", "avisos", "asistencias", "gastos", "usuarios", "mas"
        ):
            self.assertIn(key + ":[", help_function)
        self.assertIn("permisos", help_function)
        self.assertIn("Solo el administrador principal", help_function)


    def test_hubs_obey_module_permissions_and_backup_restore_permissions(self):
        self.assertIn("if(key==='gestion')return ['presupuestos','tiempos','caja','cuentas','agenda'].some", self.html)
        self.assertIn("if(key==='respaldos')return smeCanBackup(action);", self.html)
        self.assertIn("key==='mas'&&(smeCan('usuarios','view')||smeCanBackup('view'))", self.html)
        self.assertIn("if(restoreDatabaseButton&&!smeCanBackup('edit'))restoreDatabaseButton.hidden=true", self.html)

    def test_backup_types_explain_portable_merge_and_full_restore(self):
        self.assertIn("La importación JSON combina registros nuevos y no reemplaza los existentes.", self.html)
        self.assertIn("restaurar esta copia sustituye la base de datos actual", self.html)
        self.assertIn("Exportar respaldo JSON", self.html)
        self.assertIn("Exportar copia completa SQLite (.db)", self.html)
        self.assertIn("Restaurar copia completa (.db)", self.html)
        self.assertIn("hasta 7 copias diarias y 60 mensuales", self.html)



    def test_session_lock_restores_the_last_section_after_biometric_unlock(self):
        self.assertIn("function smeRememberCurrentPage()", self.html)
        self.assertIn("if(smeAuthenticated&&page)localStorage.setItem(SME_RESUME_PAGE_KEY,page)", self.html)
        self.assertIn("page=smeGetResumePage();smeResetNavigation();smeUpdateSessionBar();render();smeApplyPermissions();", self.html)

    def test_budget_route_uses_an_independent_module(self):
        self.assertIn("import { renderBudgetModule } from './src/budget/budget-module.js';", self.html)
        self.assertIn("else if(page==='presupuestos') renderBudgetModule(", self.html)
        self.assertIn("export function renderBudgetModule(ctx)", (ROOT / "src" / "budget" / "budget-module.js").read_text(encoding="utf-8"))
        self.assertNotIn("function smeSetOrientativeBudgetExpanded(toggle)", self.html)

    def test_workshop_tiles_and_dashboard_metrics_use_distinct_icons(self):
        self.assertIn("recepciones:'carReception'", self.html)
        self.assertIn("trabajos:'clipboardList'", self.html)
        self.assertIn("carReception:", self.html)
        self.assertIn("stroke-width=\".82\"", self.html)
        self.assertIn("M15.72 4.35", self.html)
        self.assertIn("M1.45 17.3", self.html)
        self.assertIn("M8.08 18.24", self.html)
        self.assertIn("vehiclesAtWork:", self.html)
        self.assertIn("m3.2 12.6", self.html)
        self.assertIn("a3.1 3.1 0 0 0 4.1 4.1l2.4 2.4", self.html)
        self.assertIn("respaldos:'databaseBackup'", self.html)
        self.assertIn("label.startsWith('Órdenes')?'activeOrders'", self.html)
        self.assertIn("label.startsWith('Vehículos')?'vehiclesAtWork'", self.html)
        self.assertIn("label.startsWith('Presupuestos')?'budgetFollowUp'", self.html)
        self.assertIn("'upcomingAppointment'", self.html)
        for icon_key in ("carReception:", "databaseBackup:", "activeOrders:", "vehiclesAtWork:", "budgetFollowUp:", "upcomingAppointment:"):
            self.assertIn(icon_key, self.html)


    def test_assistant_knowledge_review_is_owner_only_versioned_and_auditable(self):
        self.assertIn("function smeAssistantIsPrimaryOwner()", self.html)
        self.assertIn("owner&&owner.isPrimary===true&&String(owner.id)===String(smeCurrentUser.id)", self.html)
        self.assertIn("function smeAssistantKnowledgeCreate(input={})", self.html)
        self.assertIn("estado:'pendiente_revision'", self.html)
        self.assertIn("function smeAssistantKnowledgeReview(id,decision,reason)", self.html)
        self.assertIn("if(!smeAssistantIsPrimaryOwner())throw new Error", self.html)
        self.assertIn("Solo se pueden revisar propuestas pendientes", self.html)
        self.assertIn("revisadoPorUsuarioId:actor", self.html)
        self.assertIn("motivoRevision:explanation", self.html)
        self.assertIn("version=(Number(previous.version)||1)+1", self.html)
        self.assertIn("SME_ASSISTANT_RESERVED_KNOWLEDGE_CATEGORIES", self.html)
        self.assertIn("if(!(await save())){db=previous;return {saved:false,record:null};}", self.html)


    def test_assistant_knowledge_screen_and_retrieval_require_audited_approval(self):
        self.assertIn("function smeAssistantKnowledgePage()", self.html)
        self.assertIn("id=\"smeKnowledgeForm\"", self.html)
        self.assertIn("data-knowledge-review=\"aprobar\"", self.html)
        self.assertIn("data-knowledge-review=\"rechazar\"", self.html)
        self.assertIn("Propuestas pendientes", self.html)
        self.assertIn("Conocimientos aprobados", self.html)
        self.assertIn("function smeAssistantRelevantKnowledge(raw)", self.html)
        self.assertIn("smeAssistantApprovedKnowledge().map(record", self.html)
        self.assertIn("String(record.revisadoPorUsuarioId||'')!==approvedBy", self.html)
        self.assertIn("smeAssistantInvokeTool('get_approved_knowledge',{query:raw})", self.html)
        self.assertIn("const learned=knowledgeResult.ok?knowledgeResult.data:[]", self.html)

    def test_expense_approval_icon_is_not_the_cash_register_icon(self):
        self.assertIn("expenseApproval:'<path", self.html)
        self.assertIn("gastos:'expenseApproval'", self.html)
        self.assertIn("cashregister:'<rect", self.html)


    def test_assistant_greeting_survives_suggestions_render_and_has_distinct_animations(self):
        self.assertIn("smeAssistantSuggestions();", self.html)
        self.assertIn("smeAssistantEnsureCompanion(document.getElementById('smeAssistantMessages'));", self.html)
        self.assertIn("response:'./sme-assistant-automaton-response.svg'", self.html)
        self.assertIn(".sme-assistant-companion{position:relative;align-self:center;order:0;flex:0 0 50px", self.html)
        self.assertIn("if(who==='assistant'){smeAssistantCompanionSet('response',1850);setTimeout(smeAssistantCompanionPlanRest,1900)}", self.html)
        response_svg = (ROOT / "public" / "sme-assistant-automaton-response.svg").read_text(encoding="utf-8")
        self.assertEqual(response_svg.count("<animateTransform"), 2)
        self.assertIn('id="brazo_izquierdo"', response_svg)
        self.assertIn('id="brazo_derecho"', response_svg)


    def test_assistant_writing_uses_distinct_reading_and_standby_awakenings(self):
        self.assertIn("companion.dataset.mode='writing-reading'", self.html)
        self.assertIn("img.src='./sme-assistant-automaton-writing-reading.svg'", self.html)
        self.assertIn("companion.dataset.mode='writing-sleep'", self.html)
        self.assertIn("img.src='./sme-assistant-automaton-writing-sleep.svg'", self.html)
        self.assertIn("smeAssistantCompanionTimer=setTimeout(()=>{smeAssistantCompanionTimer=null;companion.classList.remove('is-writing-reading','is-writing-sleep');smeAssistantCompanionPlanRest()},idleMode==='sleep'?6300:2400)", self.html)
        reading_svg = (ROOT / "public" / "sme-assistant-automaton-writing-reading.svg").read_text(encoding="utf-8")
        sleep_svg = (ROOT / "public" / "sme-assistant-automaton-writing-sleep.svg").read_text(encoding="utf-8")
        self.assertIn('id="newspaper"', reading_svg)
        self.assertIn('values="0 0;0 26"', reading_svg)
        self.assertIn('id="left-eye-aperture"', sleep_svg)
        self.assertIn('id="standby-chest-plate"', sleep_svg)
        self.assertIn('values="0;1"', sleep_svg)


    def test_assistant_transitions_articulate_newspaper_and_match_rest_pose(self):
        pickup = (ROOT / "public" / "sme-assistant-transition-attentive-reading.svg").read_text(encoding="utf-8")
        settle = (ROOT / "public" / "sme-assistant-transition-reading-rest.svg").read_text(encoding="utf-8")
        rest = (ROOT / "public" / "sme-assistant-automaton-rest.svg").read_text(encoding="utf-8")
        for jaw in (
            'id="pinza_izquierda_mandibula_exterior"',
            'id="pinza_izquierda_mandibula_interior"',
            'id="pinza_derecha_mandibula_interior"',
            'id="pinza_derecha_mandibula_exterior"',
        ):
            self.assertIn(jaw, pickup)
        self.assertIn('attributeName="transform" type="rotate" additive="sum" values="0 91 323;0 91 323;-66 91 323;-42 91 323;-42 91 323"', pickup)
        self.assertIn('attributeName="transform" type="rotate" additive="sum" values="0 389 323;-90 389 323;-90 389 323;66 389 323;40 389 323;40 389 323"', pickup)
        self.assertIn('id="body-descent"', settle)
        self.assertIn('attributeName="transform" type="translate" values="0 0; 0 164"', settle)
        self.assertIn('id="body-compression"', settle)
        self.assertIn('attributeName="transform" type="scale" values="1 1; 1 0.829"', settle)
        head = settle.split('<!-- Head -->', 1)[1].split('</svg>', 1)[0]
        self.assertIn('attributeName="transform" type="translate" values="0 0; 0 65; 0 191.3"', head)
        self.assertNotIn('type="rotate"', head)
        self.assertIn('id="rest-body" transform="matrix(1 0 0 .829 0 164)"', rest)
        self.assertIn('<g transform="translate(0 191.3)">', rest)
        self.assertIn('id="standby-chest-plate" transform="matrix(1 0 0 .829 0 164)"', rest)


    def test_context_help_covers_sync_conflicts_and_operational_modules(self):
        self.assertIn("function smeShowContextHelp()", self.html)
        self.assertIn("conflictos:['Conflictos de sincronización'", self.html)
        for key in ("repuestosHub", "repuestosPedidos", "repuestosReposicion", "repuestosListas", "conocimientos", "tiempos", "movimientos", "eventos"):
            self.assertIn(key + ":[", self.html)
        self.assertIn("Verificá ambos valores", self.html) if "Verificá ambos valores" in self.html else self.assertIn("compará ambos valores", self.html)

    def test_context_help_actions_are_discreet_not_dominant(self):
        self.assertIn(".sme-help-tour-link", self.html)
        self.assertIn("font-size:12px!important", self.html)
        self.assertIn(".sme-info-actions [data-info-primary]", self.html)
        self.assertIn("padding:7px 11px;font-size:12px", self.html)

    def test_dashboard_vehicle_metric_opens_vehicle_module_not_work_orders(self):
        self.assertIn("dashboardMetric('🚘','Vehículos en trabajo',new Set(j.map(x=>String(x.vehiculoId||'')).filter(Boolean)).size,'vehiculos')", self.html)
        self.assertIn("dashboardMetric('🔧','Órdenes activas',j.length,'trabajos')", self.html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
