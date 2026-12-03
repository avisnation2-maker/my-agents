package com.personalai.app.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.CoroutineScope
import com.personalai.app.core.voice.OrbState
import com.personalai.app.di.ServiceLocator
import com.personalai.app.ui.components.Eyebrow
import com.personalai.app.ui.components.GlassCard
import com.personalai.app.ui.components.Pill
import com.personalai.app.ui.components.SectionRow
import com.personalai.app.ui.components.SilverSwitch
import com.personalai.app.ui.components.StatusLed
import com.personalai.app.ui.components.VictorOrb
import com.personalai.app.ui.components.WaveBars
import com.personalai.app.ui.components.androidClickable
import com.personalai.app.ui.theme.Fg
import com.personalai.app.ui.theme.Line
import com.personalai.app.ui.theme.Muted
import com.personalai.app.ui.theme.SilverBottom
import com.personalai.app.ui.theme.SilverMid
import com.personalai.app.ui.theme.SilverTop

@Composable
fun HomeScreen(onNavigate: (String) -> Unit, micPermission: (Boolean) -> Unit) {
    val state by ServiceLocator.orbState.collectAsState()
    val status by ServiceLocator.statusText.collectAsState()

    Column(Modifier.padding(horizontal = 18.dp)) {
        Spacer(Modifier.height(14.dp))
        TopBar()
        Spacer(Modifier.height(16.dp))
        Eyebrow("YOUR PERSONAL ASSISTANT")
        Text("What's up, twin?", style = com.personalai.app.ui.theme.VictorTypography.headlineLarge, color = Fg)
        Text("I'm here. What are we getting done today?", style = com.personalai.app.ui.theme.VictorTypography.bodyMedium, color = Muted)
        Spacer(Modifier.height(16.dp))

        GlassCard {
            Row(Modifier.padding(15.dp), verticalAlignment = Alignment.CenterVertically) {
                StatusLed(color = if (state == OrbState.ERROR) com.personalai.app.ui.theme.ErrorRed else com.personalai.app.ui.theme.Green)
                Spacer(Modifier.width(11.dp))
                Column(Modifier.weight(1f)) {
                    Text(when (state) {
                        OrbState.ERROR -> "Something needs your attention"
                        OrbState.IDLE -> "Your assistant is ready"
                        else -> "Assistant is ${state.name.lowercase()}"
                    }, style = com.personalai.app.ui.theme.VictorTypography.titleSmall, color = Fg)
                    Text(
                        status.ifBlank { "Cloud AI brain, local tools and voice connected." },
                        style = com.personalai.app.ui.theme.VictorTypography.bodySmall,
                        color = Muted,
                    )
                }
                Pill(when (state) {
                    OrbState.IDLE -> "READY"
                    OrbState.LISTENING -> "LISTENING"
                    OrbState.THINKING -> "THINKING"
                    OrbState.SPEAKING -> "SPEAKING"
                    OrbState.EXECUTING -> "WORKING"
                    OrbState.ERROR -> "ERROR"
                })
            }
        }

        Column(horizontalAlignment = Alignment.CenterHorizontally, modifier = Modifier.fillMaxWidth()) {
            Spacer(Modifier.height(8.dp))
            VictorOrb(state, Modifier.size(230.dp))
            WaveBars(active = state != OrbState.IDLE && state != OrbState.ERROR)
            Spacer(Modifier.height(6.dp))
            Text(when (state) {
                OrbState.IDLE -> "READY WHEN YOU ARE"
                OrbState.LISTENING -> "LISTENING"
                OrbState.THINKING -> "THINKING"
                OrbState.SPEAKING -> "SPEAKING"
                OrbState.EXECUTING -> "WORKING ON IT"
                OrbState.ERROR -> "SOMETHING WENT WRONG"
            }, style = com.personalai.app.ui.theme.VictorTypography.labelSmall, color = Color(0xFFAAB5C0))
            val detail by ServiceLocator.voice.lastHeard.collectAsState()
            if (detail.isNotBlank()) {
                Text("Heard: \"$detail\"", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
            }
            Spacer(Modifier.height(14.dp))
            MicButton {
                micPermission(false)
            }
            Spacer(Modifier.height(8.dp))
            Text("TAP AND TALK", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Color(0xFF737F8C))
        }

        Spacer(Modifier.height(14.dp))
        SectionRow("Assistant mode", "MANUAL CONTROL")
        Spacer(Modifier.height(8.dp))
        GlassCard {
            Row(Modifier.padding(15.dp), verticalAlignment = Alignment.CenterVertically) {
                ModeIcon("🛡")
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Text("Focus mode", style = com.personalai.app.ui.theme.VictorTypography.titleSmall, color = Fg)
                    Text("Keep your assistant ready for tasks and conversations.", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
                }
                val focusEnabled by ServiceLocator.settings.continuousVoice.collectAsState(initial = false)
                SilverSwitch(checked = focusEnabled, onCheckedChange = { enabled ->
                    ServiceLocator.voice.continuous = enabled
                    CoroutineScope(Dispatchers.Main).launch {
                        ServiceLocator.settings.setContinuousVoice(enabled)
                    }
                })
            }
        }

        Spacer(Modifier.height(14.dp))
        SectionRow("Quick access", "Your tools")
        Spacer(Modifier.height(8.dp))
        QuickGrid(onNavigate)

        Spacer(Modifier.height(14.dp))
        SectionRow("Recent activity", "Just for you")
        Spacer(Modifier.height(8.dp))
        val activity by ServiceLocator.database.activityDao().recent(1).collectAsState(initial = emptyList())
        GlassCard {
            Row(Modifier.padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                ModeIcon(if (activity.isEmpty()) "＋" else "•")
                Spacer(Modifier.width(10.dp))
                Column {
                    Text(activity.firstOrNull()?.detail ?: "Your workspace is taking shape", style = com.personalai.app.ui.theme.VictorTypography.labelLarge, color = Fg)
                    Text(activity.firstOrNull()?.let { formatTime(it.createdAt) } ?: "Next up: connect the assistant's brain and tools.", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
                }
            }
        }
        Spacer(Modifier.height(20.dp))
    }
}

@Composable
fun TopBar() {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(
                Modifier
                    .size(39.dp)
                    .clip(RoundedCornerShape(14.dp))
                    .androidClickable { }
                    .background(Brush.linearGradient(listOf(Color(0x15FFFFFF), Color(0x04FFFFFF), Color(0x80000000))))
                    .padding(8.dp),
                contentAlignment = Alignment.Center,
            ) {
                Text("△", color = Color(0xFFF0F4F8))
            }
            Spacer(Modifier.width(11.dp))
            Column {
                Text("PERSONAL AI", style = com.personalai.app.ui.theme.VictorTypography.labelLarge, color = Fg)
                Text("YOUR OWN ASSISTANT", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
            }
        }
        Pill("ONLINE")
    }
}

@Composable
fun ModeIcon(symbol: String) {
    Box(
        Modifier
            .size(40.dp)
            .clip(RoundedCornerShape(14.dp))
            .background(Brush.linearGradient(listOf(Color(0x15FFFFFF), Color(0x03FFFFFF))))
            .padding(10.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(symbol, color = Color(0xFFD9E1E9))
    }
}

@Composable
fun MicButton(onTap: () -> Unit) {
    Box(
        Modifier
            .size(65.dp)
            .clip(RoundedCornerShape(23.dp))
            .background(Brush.verticalGradient(listOf(SilverTop, SilverMid, SilverBottom)))
            .androidClickable(onTap),
        contentAlignment = Alignment.Center,
    ) {
        Text("🎙", style = com.personalai.app.ui.theme.VictorTypography.headlineMedium)
    }
}

@Composable
fun QuickGrid(onNavigate: (String) -> Unit) {
    val items = listOf(
        Triple("Coding", "Build and debug", "⌨"),
        Triple("My files", "Read and organise", "📄"),
        Triple("Call me", "Scheduled calls", "☎"),
        Triple("Web search", "Find information", "🔍"),
        Triple("Tasks", "Plan and automate", "▦"),
        Triple("Chat", "Talk with your AI", "💬"),
    )
    Column(verticalArrangement = Arrangement.spacedBy(9.dp)) {
        items.chunked(3).forEach { rowItems ->
            Row(horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                rowItems.forEach { (title, subtitle, symbol) ->
                    GlassCard(Modifier.weight(1f), cornerRadius = 18) {
                        Column(Modifier.androidClickable { onNavigate(if (title == "Chat") "chats" else "tools") }.padding(12.dp)) {
                            ModeIcon(symbol)
                            Spacer(Modifier.height(11.dp))
                            Text(title, style = com.personalai.app.ui.theme.VictorTypography.labelLarge, color = Fg)
                            Text(subtitle, style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
                        }
                    }
                }
                if (rowItems.size < 3) repeat(3 - rowItems.size) { Spacer(Modifier.weight(1f)) }
            }
        }
    }
}

fun formatTime(epoch: Long): String =
    java.time.Instant.ofEpochMilli(epoch).atZone(java.time.ZoneId.systemDefault())
        .format(java.time.format.DateTimeFormatter.ofPattern("MMM d · HH:mm"))
