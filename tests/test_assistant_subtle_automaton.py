from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")


def test_chat_uses_the_approved_automaton_asset_in_the_suggestions_row():
    assert 'src="./sme-assistant-automaton.svg"' in SOURCE
    assert "suggestions.insertBefore(companion,suggestions.firstChild)" in SOURCE
    assert "box.appendChild(toggle)" in SOURCE
    assert 'id="smeAssistantPanel"' in SOURCE
    assert SOURCE.count('src="./sme-assistant-automaton.svg"') == 2


def test_companion_stays_small_and_uses_low_motion_idle_animation():
    assert ".sme-assistant-companion{position:relative;align-self:center;order:0" in SOURCE
    assert "width:36px;height:42px" in SOURCE
    assert "@keyframes smeAutomatonIdle" not in SOURCE
    assert "animation:smeAutomatonGreeting .42s ease-out both" in SOURCE
    assert "animation:smeAutomatonResponse .24s ease-out both" in SOURCE
    assert "smeAssistantCompanionPlanRest" in SOURCE
    assert "smeAssistantCompanionSet(mode)" in SOURCE
    assert "SME_ASSISTANT_ATTENTIVE_MS=30*1000" in SOURCE
    assert "SME_ASSISTANT_STANDBY_AFTER_MS=150*1000" in SOURCE
    assert "smeAssistantActivityKey" in SOURCE
    assert "smeAssistantLastActivityAt" in SOURCE
    assert "@media(prefers-reduced-motion:reduce){.sme-assistant-companion img{animation:none!important}}" in SOURCE


def test_latest_assistant_reply_and_thinking_indicator_keep_the_companion_tail():
    assert ".sme-assistant-message.assistant.sme-latest-assistant::before,.sme-assistant-thinking::before" in SOURCE
    assert "left:12px;bottom:-7px" in SOURCE
    assert "transform:rotate(-45deg)" in SOURCE
    assert "smeAssistantEnsureCompanion(box)" in SOURCE
    assert "smeAssistantShowThinking" in SOURCE


def test_companion_is_restored_when_conversation_is_reopened():
    restore = SOURCE.split("function smeAssistantRestoreConversation", 1)[1].split("function smeAssistantResetConversation", 1)[0]
    assert "smeAssistantEnsureCompanion(box)" in restore


def test_assistant_panel_dimensions_and_controls_are_not_redefined_by_companion():
    assert 'id="smeAssistantPanel"' in SOURCE
    assert 'id="smeAssistantInput"' in SOURCE
    assert 'id="smeAssistantMic"' in SOURCE
    assert 'id="smeAssistantNewTopic"' in SOURCE
    assert 'id="smeAssistantTopicHistory"' in SOURCE


def test_floating_launcher_keeps_its_original_appearance_unchanged():
    launcher = SOURCE.split('id="smeAssistantLauncher"', 1)[1].split("</button>", 1)[0]
    assert 'r="5.7" fill="#302a20"' in launcher
    assert "STAND BY" not in launcher
    assert 'width="16" height="7"' in launcher


def test_automaton_has_static_greeting_sleep_and_newspaper_poses_cached_offline():
    sw = (Path(__file__).resolve().parents[1] / "public" / "sw.js").read_text(encoding="utf-8")
    for asset in (
        "sme-assistant-automaton-welcome.svg",
        "sme-assistant-automaton-rest.svg",
        "sme-assistant-automaton-newspaper.svg",
    ):
        assert asset in SOURCE
        assert asset in sw
    assert "sme-taller-v32" in sw


def test_companion_uses_event_driven_poses_and_no_permanent_idle_loop():
    assert "animation:smeAutomatonIdle" not in SOURCE
    assert "smeAssistantCompanionSet('greeting',2300)" in SOURCE
    assert "smeAssistantCompanionPlanRest" in SOURCE
    assert "30*1000" in SOURCE
    assert "150*1000" in SOURCE
    assert "smeAssistantCompanionStop()" in SOURCE


def test_base_automaton_svg_has_no_permanent_eye_or_lamp_animation():
    svg = (Path(__file__).resolve().parents[1] / "public" / "sme-assistant-automaton.svg").read_text(encoding="utf-8")
    assert "smeEyeBlink" not in svg
    assert "smeLampPulse" not in svg



def test_companion_idle_state_uses_persisted_activity_and_separate_30_and_150_second_thresholds():
    assert "sme_assistant_last_activity_at_v1" in SOURCE
    assert "localStorage.setItem(key,String(now))" in SOURCE
    assert "Date.now()-smeAssistantLastActivityAt()" in SOURCE
    assert "elapsed<SME_ASSISTANT_ATTENTIVE_MS?'attentive':elapsed<SME_ASSISTANT_STANDBY_AFTER_MS?'reading':'sleep'" in SOURCE


def test_idle_pose_timer_runs_only_while_chat_is_open_and_page_is_visible():
    plan = SOURCE.split("function smeAssistantCompanionPlanRest()", 1)[1].split("function smeAssistantCompanionStop()", 1)[0]
    assert "if(!panel||panel.hidden||document.visibilityState==='hidden')return" in plan
    assert "smeAssistantCompanionStop()" in SOURCE
    assert "else smeAssistantCompanionStop()" in SOURCE


def test_opening_chat_restores_idle_pose_without_resetting_last_activity():
    opened = SOURCE.split("function smeAssistantOpen()", 1)[1].split("function smeAssistantPrepareBudgetDraft", 1)[0]
    assert "smeAssistantLastActivityAt()" in opened
    assert "smeAssistantCompanionPlanRest()" in opened
    assert "smeAssistantRecordActivity()" not in opened



def test_newspaper_pose_has_half_lidded_downward_eyes_and_open_two_page_paper():
    svg = (Path(__file__).resolve().parents[1] / "public" / "sme-assistant-automaton-newspaper.svg").read_text(encoding="utf-8")
    assert 'id="newspaper"' in svg
    assert 'id="newspaper-grippers"' in svg
    assert 'id="leftEyeClip"' in svg and 'id="rightEyeClip"' in svg
    assert 'cx="174" cy="111" r="13"' in svg
    assert 'cx="306" cy="111" r="13"' in svg
    assert svg.count('fill="#e8d7b3"') == 2
