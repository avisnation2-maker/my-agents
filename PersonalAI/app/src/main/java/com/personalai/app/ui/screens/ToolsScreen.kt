package com.personalai.app.ui.screens

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.personalai.app.core.automation.VictorAccessibilityService
import com.personalai.app.di.ServiceLocator
import com.personalai.app.ui.components.Eyebrow
import com.personalai.app.ui.components.GlassCard
import com.personalai.app.ui.components.Pill
import com.personalai.app.ui.components.SilverSwitch
import com.personalai.app.ui.components.androidClickable
import com.personalai.app.ui.theme.Fg
import com.personalai.app.ui.theme.Green
import com.personalai.app.ui.theme.Muted

@Composable
fun ToolsScreen(onNavigate: (String) -> Unit, micPermission: (Boolean) -> Unit) {
    val orb by ServiceLocator.orbState.collectAsState()
    val accessibilityConnected = VictorAccessibilityService.isConnected()
    val emergencyStopped = ServiceLocator.phone.emergencyStopped

    Column(Modifier.padding(horizontal = 18.dp)) {
        Spacer(Modifier.height(14.dp))
        Eyebrow("GET THINGS DONE")
        Text("Your tools", style = com.personalai.app.ui.theme.VictorTypography.headlineMedium, color = Fg)
        Text("Your assistant's workspace for getting things done.", style = com.personalai.app.ui.theme.VictorTypography.bodyMedium, color = Muted)
        Spacer(Modifier.height(12.dp))

        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Voice session", style = com.personalai.app.ui.theme.VictorTypography.titleSmall, color = Fg)
                Text("Talk hands-free. The orb shows the live state.", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
            }
            MicButton(onTap = { micPermission(false) })
        }
        Spacer(Modifier.height(12.dp))

        val tasks by ServiceLocator.database.scheduledTaskDao().active().collectAsState(initial = emptyList())
        ToolCard("Scheduled calls and tasks", "${tasks.size} active") {
            Column {
                if (tasks.isEmpty()) {
                    Text("Nothing scheduled. Try: \"Call me tomorrow at 8 AM\" in Chats.", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
                } else {
                    tasks.take(5).forEach { task ->
                        Row(Modifier.padding(vertical = 4.dp)) {
                            Text("•", color = Green)
                            Spacer(Modifier.width(8.dp))
                            Text("${task.title} — ${formatTime(task.triggerAt)}${if (task.kind == "call") " (voice call)" else ""}", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Fg)
                        }
                    }
                }
            }
        }
        ToolCard("Phone automation", if (emergencyStopped) "EMERGENCY STOP" else if (accessibilityConnected) "FULL ACCESS" else "INTENTS ONLY") {
            Column {
                Text(
                    if (accessibilityConnected)
                        "Accessibility is on: the assistant can read the screen, tap, scroll and type when you ask."
                    else
                        "Intent actions are active (open apps, alarms, share, dial drafts). Enable Accessibility for on-screen automation.",
                    style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted,
                )
                Spacer(Modifier.height(10.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Pill(if (emergencyStopped) "STOPPED" else if (accessibilityConnected) "CONNECTED" else "BASIC")
                    Spacer(Modifier.width(10.dp))
                    Text(
                        if (emergencyStopped) "Resume automation" else "Emergency stop",
                        style = com.personalai.app.ui.theme.VictorTypography.labelLarge,
                        color = if (emergencyStopped) Green else Color(0xFFF09A91),
                        modifier = Modifier.androidClickable { ServiceLocator.phone.emergencyStopped = !ServiceLocator.phone.emergencyStopped },
                    )
                    Spacer(Modifier.weight(1f))
                    Text(
                        "Open Android settings",
                        style = com.personalai.app.ui.theme.VictorTypography.labelLarge,
                        color = Muted,
                        modifier = Modifier.androidClickable { ServiceLocator.phone.openSettings() },
                    )
                }
            }
        }
        ToolCard("File intelligence", "PDF · DOCX · CSV · TXT") {
            Text("Ask in chat: \"Summarise this PDF\" — the assistant will ask you to pick the file safely through Android's file picker.", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
        }
        ToolCard("Internet research", "DuckDuckGo (configurable)") {
            Text("Ask in chat: \"Research smartphone prices\" — results include citations. Configure the provider in Settings.", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
        }
        ToolCard("Coding agent", "Local, no execution") {
            Text("Ask in chat about code, debugging and project structure. The device cannot compile code — the agent says so honestly.", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
        }
        Spacer(Modifier.height(20.dp))
    }
}

@Composable
fun ToolCard(title: String, status: String, content: @Composable () -> Unit) {
    Spacer(Modifier.height(8.dp))
    GlassCard {
        Column(Modifier.padding(15.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                ModeIcon("◆")
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Text(title, style = com.personalai.app.ui.theme.VictorTypography.titleSmall, color = Fg)
                    Text(status, style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
                }
            }
            Spacer(Modifier.height(10.dp))
            content()
        }
    }
}
