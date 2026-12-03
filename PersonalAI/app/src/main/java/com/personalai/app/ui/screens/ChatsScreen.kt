package com.personalai.app.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.personalai.app.core.memory.ConversationEntity
import com.personalai.app.core.voice.OrbState
import com.personalai.app.di.ServiceLocator
import com.personalai.app.ui.components.Eyebrow
import com.personalai.app.ui.components.GlassCard
import com.personalai.app.ui.components.VictorOrb
import com.personalai.app.ui.components.androidClickable
import com.personalai.app.ui.theme.Fg
import com.personalai.app.ui.theme.Line
import com.personalai.app.ui.theme.Muted
import com.personalai.app.ui.theme.SilverBottom
import com.personalai.app.ui.theme.SilverMid
import com.personalai.app.ui.theme.SilverTop
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch
import java.util.UUID

@Composable
fun ChatsScreen(micPermission: (Boolean) -> Unit) {
    var activeConversation by remember { mutableStateOf<String?>(null) }
    val conversationId = activeConversation ?: remember {
        UUID.randomUUID().toString().also { activeConversation = it }
    }

    val messages by ServiceLocator.database.conversationDao().messages(conversationId).collectAsState(initial = emptyList())
    val streaming by ServiceLocator.streamingText.collectAsState()
    val state by ServiceLocator.orbState.collectAsState()

    LaunchedEffect(Unit) {
        ServiceLocator.voice.onFinalSpeech = { heard ->
            CoroutineScope(Dispatchers.Main.immediate).launch { runTurn(heard, conversationId) }
        }
    }

    Column(
        Modifier
            .fillMaxSize()
            .padding(horizontal = 18.dp)
            .imePadding(),
    ) {
        Spacer(Modifier.height(14.dp))
        Eyebrow("YOUR CONVERSATIONS")
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Chats", style = com.personalai.app.ui.theme.VictorTypography.headlineMedium, color = Fg, modifier = Modifier.weight(1f))
            Text(
                "+ New",
                style = com.personalai.app.ui.theme.VictorTypography.labelLarge,
                color = com.personalai.app.ui.theme.Green,
                modifier = Modifier.androidClickable { activeConversation = UUID.randomUUID().toString() },
            )
        }
        Spacer(Modifier.height(8.dp))

        LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            if (messages.isEmpty() && streaming.isBlank()) {
                item {
                    GlassCard {
                        Column(Modifier.padding(15.dp)) {
                            Text("No messages yet.", style = com.personalai.app.ui.theme.VictorTypography.labelLarge, color = Fg)
                            Text("Say hello — type below or tap the microphone.", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
                        }
                    }
                }
            }
            items(messages) { message ->
                MessageBubble(role = message.role, content = message.content)
            }
            if (streaming.isNotBlank()) {
                item { MessageBubble(role = "assistant", content = streaming, live = true) }
            }
        }

        Spacer(Modifier.height(10.dp))
        ChatInputRow(
            micPermission = micPermission,
            onSend = { text ->
                CoroutineScope(Dispatchers.Main.immediate).launch { runTurn(text, conversationId) }
            },
            state = state,
        )
        Spacer(Modifier.height(6.dp))
    }
}

private suspend fun runTurn(text: String, conversationId: String) {
    val voice = ServiceLocator.voice
    ServiceLocator.coordinator.sendUserMessage(text, conversationId)
    val ttsEnabled = ServiceLocator.settings.ttsEnabled.first()
    if (ttsEnabled && voice.state.value != OrbState.ERROR) {
        val last = ServiceLocator.database.conversationDao()
            .recentMessages(conversationId, 1).firstOrNull()
        if (last != null && last.role == "assistant") voice.speak(last.content.take(600))
    }
    if (voice.continuous && voice.state.value != OrbState.ERROR) voice.startListening()
}

@Composable
fun MessageBubble(role: String, content: String, live: Boolean = false) {
    val isUser = role == "user"
    Row(Modifier.fillMaxWidth(), horizontalArrangement = if (isUser) Arrangement.End else Arrangement.Start) {
        Box(
            Modifier
                .widthIn(max = 320.dp)
                .clip(RoundedCornerShape(if (isUser) 18.dp else 20.dp))
                .background(
                    when {
                        isUser -> Brush.verticalGradient(listOf(SilverTop, SilverMid, SilverBottom))
                        else -> Brush.linearGradient(listOf(Color(0x0EFFFFFF), Color(0x03FFFFFF)))
                    }
                )
                .then(if (!isUser) Modifier.border(1.dp, Line, RoundedCornerShape(20.dp)) else Modifier)
                .padding(horizontal = 14.dp, vertical = 11.dp),
        ) {
            Text(
                content.ifBlank { if (live) "…" else "" },
                style = TextStyle(fontSize = 13.sp, lineHeight = 19.sp),
                color = if (isUser) Color(0xFF171C22) else Fg,
            )
        }
    }
}

@Composable
fun ChatInputRow(micPermission: (Boolean) -> Unit, onSend: (String) -> Unit, state: OrbState) {
    var text by remember { mutableStateOf("") }
    Row(verticalAlignment = Alignment.CenterVertically) {
        Box(
            Modifier
                .weight(1f)
                .clip(RoundedCornerShape(20.dp))
                .background(Color(0x0EFFFFFF))
                .padding(horizontal = 14.dp, vertical = 4.dp),
        ) {
            BasicTextField(
                value = text,
                onValueChange = { text = it },
                textStyle = TextStyle(fontSize = 13.sp, color = Fg),
                modifier = Modifier
                    .fillMaxWidth()
                    .height(44.dp)
                    .androidClickable { },
                decorationBox = { inner ->
                    Box(contentAlignment = Alignment.CenterStart) {
                        if (text.isEmpty()) Text("Message your assistant…", style = TextStyle(fontSize = 13.sp), color = Muted)
                        inner()
                    }
                },
            )
        }
        Spacer(Modifier.width(8.dp))
        MicButton(onTap = { micPermission(false) })
        Spacer(Modifier.width(8.dp))
        Box(
            Modifier
                .size(52.dp)
                .clip(RoundedCornerShape(18.dp))
                .background(Brush.verticalGradient(listOf(SilverTop, SilverMid, SilverBottom)))
                .androidClickable {
                    if (text.isNotBlank()) {
                        onSend(text.trim())
                        text = ""
                    }
                },
            contentAlignment = Alignment.Center,
        ) {
            Text("↑", style = TextStyle(fontSize = 20.sp, fontWeight = FontWeight.Bold), color = Color(0xFF171C22))
        }
    }
}
