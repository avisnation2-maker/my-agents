package com.personalai.app

import android.Manifest
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.ui.graphics.graphicsLayer
import com.personalai.app.core.scheduling.TaskScheduler
import com.personalai.app.ui.components.androidClickable
import com.personalai.app.di.ServiceLocator
import com.personalai.app.ui.screens.ActivityScreen
import com.personalai.app.ui.screens.ChatsScreen
import com.personalai.app.ui.screens.HomeScreen
import com.personalai.app.ui.screens.SettingsScreen
import com.personalai.app.ui.screens.ApprovalDialog
import com.personalai.app.ui.screens.VoiceSessionDialog
import com.personalai.app.ui.screens.ToolsScreen
import com.personalai.app.ui.theme.Bg
import com.personalai.app.ui.theme.BgGradient1
import com.personalai.app.ui.theme.BgGradient2
import com.personalai.app.ui.theme.BgGradient3
import com.personalai.app.ui.theme.Fg
import com.personalai.app.ui.theme.Line
import com.personalai.app.ui.theme.Muted
import com.personalai.app.ui.theme.NavBg
import com.personalai.app.ui.theme.PersonalAiTheme

class MainActivity : ComponentActivity() {

    private val micPermission = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) ServiceLocator.voice.startListening()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val startVoice = intent?.getBooleanExtra("start_voice_session", false) ?: false
        val taskTitle = intent?.getStringExtra(TaskScheduler.EXTRA_TITLE)
        setContent {
            PersonalAiTheme {
                var selectedTab by remember { mutableStateOf("home") }
                var pendingVoiceSession by remember { mutableStateOf(startVoice) }
                var sessionTitle by remember { mutableStateOf(taskTitle ?: "Scheduled voice session") }

                LaunchedEffect(intent) {
                    val v = intent?.getBooleanExtra("start_voice_session", false) ?: false
                    if (v) { pendingVoiceSession = true; sessionTitle = intent.getStringExtra(TaskScheduler.EXTRA_TITLE) ?: sessionTitle }
                }

                PersonalAiAppUi(
                    selectedTab = selectedTab,
                    onTabSelected = { selectedTab = it },
                    pendingVoiceSession = pendingVoiceSession,
                    onVoiceSessionHandled = { pendingVoiceSession = false },
                    sessionTitle = sessionTitle,
                    micPermission = { granted ->
                        if (granted) ServiceLocator.voice.startListening() else micPermission.launch(Manifest.permission.RECORD_AUDIO)
                    },
                )
            }
        }
    }
}

@Composable
fun PersonalAiAppUi(
    selectedTab: String,
    onTabSelected: (String) -> Unit,
    pendingVoiceSession: Boolean,
    onVoiceSessionHandled: () -> Unit,
    sessionTitle: String,
    micPermission: (Boolean) -> Unit,
) {
    Box(
        Modifier
            .fillMaxSize()
            .background(
                Brush.verticalGradient(
                    0f to Color(0x20B6C8DD),
                    0.12f to BgGradient1,
                    0.55f to BgGradient2,
                    1f to BgGradient3,
                    startY = 0f,
                )
            ),
    ) {
        AmbientBlobs()
        Column(
            Modifier
                .fillMaxSize()
                .padding(bottom = 96.dp),
        ) {
            when (selectedTab) {
                "home" -> HomeScreen(onNavigate = onTabSelected, micPermission = micPermission)
                "chats" -> ChatsScreen(micPermission = micPermission)
                "tools" -> ToolsScreen(onNavigate = onTabSelected, micPermission = micPermission)
                "activity" -> ActivityScreen()
                "settings" -> SettingsScreen()
            }
        }
        Box(Modifier.align(Alignment.BottomCenter)) {
            BottomNav(selectedTab, onTabSelected)
        }
    }
    ApprovalDialog()
    if (pendingVoiceSession) {
        VoiceSessionDialog(title = sessionTitle, micPermission = micPermission, onDismiss = onVoiceSessionHandled)
    }
}

@Composable
fun AmbientBlobs() {
    val transition = rememberInfiniteTransition(label = "ambient")
    val drift by transition.animateFloat(
        initialValue = -1f, targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(14000, easing = LinearEasing), RepeatMode.Reverse),
        label = "drift",
    )
    Box(
        Modifier
            .offset(x = (-140).dp + (18 * drift).dp, y = 240.dp)
            .width(260.dp)
            .height(260.dp)
            .clip(RoundedCornerShape(200.dp))
            .background(Color(0x219EBBE0).copy(alpha = 0.10f))
            .graphicsLayer { alpha = 0.35f },
    )
    Box(
        Modifier
            .offset(x = 260.dp - (14 * drift).dp, y = 430.dp)
            .width(260.dp)
            .height(260.dp)
            .clip(RoundedCornerShape(200.dp))
            .background(Color(0x21788FAE).copy(alpha = 0.10f))
            .graphicsLayer { alpha = 0.35f },
    )
}

@Composable
fun BottomNav(selected: String, onSelect: (String) -> Unit) {
    val items = listOf(
        "home" to "Home",
        "chats" to "Chats",
        "tools" to "Tools",
        "activity" to "Activity",
        "settings" to "Settings",
    )
    Row(
        Modifier
            .padding(bottom = 10.dp)
            .padding(WindowInsets.navigationBars.asPaddingValues().let { androidx.compose.foundation.layout.PaddingValues(bottom = it.calculateBottomPadding()) })
            .fillMaxWidth(0.94f)
            .clip(RoundedCornerShape(24.dp))
            .background(NavBg)
            .padding(7.dp),
        horizontalArrangement = androidx.compose.foundation.layout.Arrangement.spacedBy(4.dp),
    ) {
        items.forEach { (id, label) ->
            val active = selected == id
            Box(
                Modifier
                    .weight(1f)
                    .height(52.dp)
                    .clip(RoundedCornerShape(17.dp))
                    .background(if (active) Brush.verticalGradient(listOf(Color(0x17FFFFFF), Color(0x06FFFFFF))) else Brush.verticalGradient(listOf(Color.Transparent, Color.Transparent)))
                    .androidClickable { onSelect(id) },
                contentAlignment = Alignment.Center,
            ) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(
                        when (id) {
                            "home" -> "⌂"
                            "chats" -> "💬"
                            "tools" -> "▦"
                            "activity" -> "📈"
                            else -> "⚙"
                        },
                        color = if (active) Fg else Color(0xFF7F8A97),
                    )
                    Text(label, style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = if (active) Fg else Color(0xFF7F8A97))
                }
            }
        }
    }
}
