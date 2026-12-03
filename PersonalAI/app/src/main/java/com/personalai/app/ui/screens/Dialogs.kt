package com.personalai.app.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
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
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.personalai.app.core.voice.OrbState
import com.personalai.app.di.ServiceLocator
import com.personalai.app.ui.components.GlassCard
import com.personalai.app.ui.components.Pill
import com.personalai.app.ui.components.StatusLed
import com.personalai.app.ui.components.VictorOrb
import com.personalai.app.ui.components.WaveBars
import com.personalai.app.ui.components.androidClickable
import com.personalai.app.ui.theme.Fg
import com.personalai.app.ui.theme.Green
import com.personalai.app.ui.theme.Muted
import com.personalai.app.ui.theme.SilverBottom
import com.personalai.app.ui.theme.SilverMid
import com.personalai.app.ui.theme.SilverTop

@Composable
fun ApprovalDialog() {
    val request by ServiceLocator.approvalRequest.collectAsState()
    request?.let { (toolName, arguments) ->
        Box(
            Modifier
                .fillMaxSize()
                .background(Color(0x99000000)),
            contentAlignment = Alignment.Center,
        ) {
            GlassCard(Modifier.padding(24.dp), cornerRadius = 22) {
                Column(Modifier.padding(18.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        StatusLed(color = Color(0xFFF0CA77))
                        Spacer(Modifier.width(10.dp))
                        Text("Approval required", style = com.personalai.app.ui.theme.VictorTypography.titleMedium, color = Fg)
                    }
                    Spacer(Modifier.height(10.dp))
                    Text("The assistant wants to run: $toolName", style = TextStyle(fontSize = 13.sp), color = Fg)
                    Spacer(Modifier.height(6.dp))
                    Text(arguments.take(300), style = TextStyle(fontSize = 11.sp, lineHeight = 15.sp), color = Muted)
                    Spacer(Modifier.height(14.dp))
                    Row {
                        Box(
                            Modifier
                                .weight(1f)
                                .clip(RoundedCornerShape(16.dp))
                                .background(Brush.verticalGradient(listOf(SilverTop, SilverMid, SilverBottom)))
                                .androidClickable { ServiceLocator.respondApproval(true) }
                                .padding(vertical = 12.dp),
                            contentAlignment = Alignment.Center,
                        ) { Text("Approve", color = Color(0xFF171C22), style = TextStyle(fontSize = 13.sp)) }
                        Spacer(Modifier.width(10.dp))
                        Box(
                            Modifier
                                .weight(1f)
                                .clip(RoundedCornerShape(16.dp))
                                .background(Color(0x14FFFFFF))
                                .androidClickable { ServiceLocator.respondApproval(false) }
                                .padding(vertical = 12.dp),
                            contentAlignment = Alignment.Center,
                        ) { Text("Decline", color = Fg, style = TextStyle(fontSize = 13.sp)) }
                    }
                }
            }
        }
    }
}

@Composable
fun VoiceSessionDialog(title: String, micPermission: (Boolean) -> Unit, onDismiss: () -> Unit) {
    val state by ServiceLocator.orbState.collectAsState()
    val heard by ServiceLocator.voice.lastHeard.collectAsState()
    Box(
        Modifier
            .fillMaxSize()
            .background(Color(0xF0090B0F)),
        contentAlignment = Alignment.Center,
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally, modifier = Modifier.padding(24.dp)) {
            Pill("SCHEDULED VOICE SESSION")
            Spacer(Modifier.height(8.dp))
            Text(title, style = com.personalai.app.ui.theme.VictorTypography.headlineMedium, color = Fg)
            Spacer(Modifier.height(18.dp))
            VictorOrb(state, Modifier.size(220.dp))
            WaveBars(active = state != OrbState.IDLE)
            Spacer(Modifier.height(8.dp))
            Text(
                when (state) {
                    OrbState.IDLE -> "Tap the mic to begin"
                    OrbState.LISTENING -> "Listening…"
                    OrbState.THINKING -> "Thinking…"
                    OrbState.SPEAKING -> "Speaking…"
                    OrbState.EXECUTING -> "Working…"
                    OrbState.ERROR -> ServiceLocator.voice.error.value
                },
                style = com.personalai.app.ui.theme.VictorTypography.bodyMedium, color = Muted,
            )
            if (heard.isNotBlank()) Text("Heard: \"$heard\"", style = TextStyle(fontSize = 11.sp), color = Muted)
            Spacer(Modifier.height(20.dp))
            MicButton(onTap = { micPermission(false) })
            Spacer(Modifier.height(16.dp))
            Text(
                "End session",
                style = com.personalai.app.ui.theme.VictorTypography.labelLarge,
                color = Color(0xFFF09A91),
                modifier = Modifier.androidClickable {
                    ServiceLocator.voice.stopListening()
                    ServiceLocator.voice.stopSpeaking()
                    onDismiss()
                },
            )
        }
    }
}
