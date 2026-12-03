package com.personalai.app.core.tools

import com.personalai.app.core.automation.PhoneAutomation
import com.personalai.app.core.automation.VictorAccessibilityService
import kotlinx.serialization.json.JsonObject

class OpenAppTool(private val phone: PhoneAutomation) : Tool {
    override val name = "open_app"
    override val description = "Open an installed app by name (e.g. 'WhatsApp'). Returns the package that was launched."
    override val parametersSchema = """{"type":"object","properties":{"app":{"type":"string","description":"App display name"}},"required":["app"]}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val query = Args.str(args, "app")
        if (query.isBlank()) return ToolResult.fail("No app name given.")
        val app = phone.resolveApp(query) ?: return ToolResult.fail("No installed app matches '$query'.")
        return if (phone.openApp(app.packageName)) ToolResult.ok("Launched ${app.label} (${app.packageName}).")
        else ToolResult.fail("Could not launch ${app.label}.")
    }
}

class OpenUrlTool(private val phone: PhoneAutomation) : Tool {
    override val name = "open_url"
    override val description = "Open a URL in the device browser."
    override val parametersSchema = """{"type":"object","properties":{"url":{"type":"string"}},"required":["url"]}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val url = Args.str(args, "url")
        return if (phone.openUrl(url)) ToolResult.ok("Opened $url.") else ToolResult.fail("Could not open $url.")
    }
}

class DialTool(private val phone: PhoneAutomation) : Tool {
    override val name = "dial"
    override val description = "Open the dialer with a number pre-filled. This never places the call automatically."
    override val parametersSchema = """{"type":"object","properties":{"number":{"type":"string"}},"required":["number"]}"""
    override val riskLevel = RiskLevel.SENSITIVE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val number = Args.str(args, "number")
        return if (phone.dial(number)) ToolResult.ok("Dialer opened with $number. The user must press call.") else ToolResult.fail("Could not open dialer.")
    }
}

class DraftSmsTool(private val phone: PhoneAutomation) : Tool {
    override val name = "draft_sms"
    override val description = "Open the SMS app with a drafted message. Nothing is sent without the user pressing send."
    override val parametersSchema = """{"type":"object","properties":{"number":{"type":"string"},"message":{"type":"string"}},"required":["number","message"]}"""
    override val riskLevel = RiskLevel.SENSITIVE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val number = Args.str(args, "number")
        val message = Args.str(args, "message")
        return if (phone.smsDraft(number, message)) ToolResult.ok("SMS draft opened for $number. Not sent until the user sends it.") else ToolResult.fail("Could not open SMS draft.")
    }
}

class SetAlarmTool(private val phone: PhoneAutomation) : Tool {
    override val name = "set_alarm"
    override val description = "Set a device alarm via the clock app."
    override val parametersSchema = """{"type":"object","properties":{"hour":{"type":"integer"},"minute":{"type":"integer"},"label":{"type":"string"}},"required":["hour","minute"]}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val hour = Args.int(args, "hour", -1)
        val minute = Args.int(args, "minute", 0)
        if (hour !in 0..23) return ToolResult.fail("Hour must be 0-23.")
        val label = Args.str(args, "label", "Personal AI")
        return if (phone.setAlarm(hour, minute, label)) ToolResult.ok("Alarm set for ${hour.toString().padStart(2, '0')}:${minute.toString().padStart(2, '0')} ('$label').") else ToolResult.fail("Could not set alarm.")
    }
}

class SetTimerTool(private val phone: PhoneAutomation) : Tool {
    override val name = "set_timer"
    override val description = "Set a device timer for a number of seconds."
    override val parametersSchema = """{"type":"object","properties":{"seconds":{"type":"integer"},"label":{"type":"string"}},"required":["seconds"]}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val seconds = Args.int(args, "seconds", 0)
        if (seconds <= 0) return ToolResult.fail("Seconds must be positive.")
        return if (phone.setTimer(seconds, Args.str(args, "label", "Personal AI timer"))) ToolResult.ok("Timer set for $seconds seconds.") else ToolResult.fail("Could not set timer.")
    }
}

class OpenSettingsTool(private val phone: PhoneAutomation) : Tool {
    override val name = "open_settings"
    override val description = "Open a system settings screen: general, wifi, bluetooth, display, sound or battery."
    override val parametersSchema = """{"type":"object","properties":{"screen":{"type":"string","enum":["general","wifi","bluetooth","display","sound","battery"]}}}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult =
        if (phone.openSettings(Args.str(args, "screen", "general"))) ToolResult.ok("Opened settings.") else ToolResult.fail("Could not open settings.")
}

class ShareTextTool(private val phone: PhoneAutomation) : Tool {
    override val name = "share_text"
    override val description = "Open the Android share sheet with text."
    override val parametersSchema = """{"type":"object","properties":{"text":{"type":"string"}},"required":["text"]}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val text = Args.str(args, "text")
        return if (phone.shareText(text)) ToolResult.ok("Share sheet opened.") else ToolResult.fail("Could not open share sheet.")
    }
}

class CalendarEventTool(private val phone: PhoneAutomation) : Tool {
    override val name = "add_calendar_event"
    override val description = "Open the calendar app pre-filled with a new event (title, description, epoch millis start)."
    override val parametersSchema = """{"type":"object","properties":{"title":{"type":"string"},"description":{"type":"string"},"startMillis":{"type":"integer"}},"required":["title","startMillis"]}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val title = Args.str(args, "title")
        val start = Args.long(args, "startMillis", 0)
        return if (phone.addCalendarEvent(title, Args.str(args, "description"), start)) ToolResult.ok("Calendar event draft opened.") else ToolResult.fail("Could not open calendar.")
    }
}

class ReadScreenTool : Tool {
    override val name = "read_screen"
    override val description = "Read the text content currently visible on the screen (requires Accessibility permission)."
    override val parametersSchema = """{"type":"object","properties":{}}"""
    override val riskLevel = RiskLevel.SENSITIVE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val service = VictorAccessibilityService.instance
            ?: return ToolResult.fail("Accessibility service is not enabled. Enable it in Settings > Accessibility.")
        return ToolResult.ok(service.readScreen())
    }
}

class TapScreenTool : Tool {
    override val name = "tap_screen"
    override val description = "Tap the screen at given coordinates (requires Accessibility permission)."
    override val parametersSchema = """{"type":"object","properties":{"x":{"type":"integer"},"y":{"type":"integer"}},"required":["x","y"]}"""
    override val riskLevel = RiskLevel.SENSITIVE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val service = VictorAccessibilityService.instance
            ?: return ToolResult.fail("Accessibility service is not enabled.")
        val x = Args.int(args, "x", -1)
        val y = Args.int(args, "y", -1)
        if (x < 0 || y < 0) return ToolResult.fail("Invalid coordinates.")
        return if (service.tap(x, y)) ToolResult.ok("Tapped ($x, $y).") else ToolResult.fail("Gesture dispatch failed.")
    }
}

class ScrollScreenTool : Tool {
    override val name = "scroll_screen"
    override val description = "Scroll the current screen down (requires Accessibility permission)."
    override val parametersSchema = """{"type":"object","properties":{}}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val service = VictorAccessibilityService.instance
            ?: return ToolResult.fail("Accessibility service is not enabled.")
        return if (service.scrollDown()) ToolResult.ok("Scrolled down.") else ToolResult.fail("Gesture dispatch failed.")
    }
}

class EnterTextTool : Tool {
    override val name = "enter_text"
    override val description = "Type text into the currently focused input field (requires Accessibility permission)."
    override val parametersSchema = """{"type":"object","properties":{"text":{"type":"string"}},"required":["text"]}"""
    override val riskLevel = RiskLevel.SENSITIVE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val service = VictorAccessibilityService.instance
            ?: return ToolResult.fail("Accessibility service is not enabled.")
        return if (service.enterText(Args.str(args, "text"))) ToolResult.ok("Text entered.") else ToolResult.fail("No focused input field or action failed.")
    }
}
