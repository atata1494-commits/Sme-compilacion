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
    assert "@keyframes smeAutomatonIdle" in SOURCE
    assert "animation:smeAutomatonIdle 5.8s ease-in-out infinite" in SOURCE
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
