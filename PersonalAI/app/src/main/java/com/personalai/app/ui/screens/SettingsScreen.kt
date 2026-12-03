package com.personalai.app.ui.screens

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch
import com.personalai.app.core.settings.ApiKeyStore
import com.personalai.app.di.ServiceLocator
import com.personalai.app.ui.components.Eyebrow
import com.personalai.app.ui.components.GlassCard
import com.personalai.app.ui.components.SectionRow
import com.personalai.app.ui.components.SilverSwitch
import com.personalai.app.ui.theme.Fg
import com.personalai.app.ui.theme.Green
import com.personalai.app.ui.theme.Muted

@Composable
fun SettingsScreen() {
    val s = ServiceLocator.settings
    var provider by remember { mutableStateOf("") }
    var model by remember { mutableStateOf("") }
    var apiKey by remember { mutableStateOf("") }
    var searchProvider by remember { mutableStateOf("") }
    var personality by remember { mutableStateOf("") }
    var ttsEnabled by remember { mutableStateOf(true) }
    var ttsRate by remember { mutableStateOf(1.0f) }
    var offlineMode by remember { mutableStateOf(false) }
    var dataSaver by remember { mutableStateOf(false) }
    var saved by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        provider = s.providerUrl.first()
        model = s.model.first()
        apiKey = ApiKeyStore.get(ServiceLocator.appContext)
        searchProvider = s.searchProvider.first()
        personality = s.personality.first()
        ttsEnabled = s.ttsEnabled.first()
        ttsRate = s.ttsRate.first()
        offlineMode = s.offlineMode.first()
        dataSaver = s.dataSaver.first()
    }

    Column(
        Modifier
            .padding(horizontal = 18.dp)
            .verticalScroll(rememberScrollState()),
    ) {
        Spacer(Modifier.height(14.dp))
        Eyebrow("MAKE IT YOURS")
        Text("Settings", style = com.personalai.app.ui.theme.VictorTypography.headlineMedium, color = Fg)
        Text("Personalise how your assistant looks, sounds and works.", style = com.personalai.app.ui.theme.VictorTypography.bodyMedium, color = Muted)
        Spacer(Modifier.height(12.dp))

        SectionRow("AI provider", "OPENAI-COMPATIBLE")
        Spacer(Modifier.height(8.dp))
        GlassCard {
            Column(Modifier.padding(15.dp)) {
                SettingField("API base URL", provider) { provider = it }
                SettingField("Model", model) { model = it }
                SettingField("API key (encrypted on device)", apiKey) { apiKey = it }
                SettingField("Search provider URL prefix", searchProvider) { searchProvider = it }
                Spacer(Modifier.height(10.dp))
                Text(
                    "Save configuration",
                    style = com.personalai.app.ui.theme.VictorTypography.labelLarge,
                    color = Green,
                    modifier = Modifier
                        .padding(vertical = 6.dp)
                        .let { it },
                )
                androidx.compose.material3.TextButton(onClick = {
                    CoroutineScope(Dispatchers.Main.immediate).launch {
                        s.setProviderUrl(provider)
                        s.setModel(model)
                        s.setSearchProvider(searchProvider)
                        s.setPersonality(personality)
                        ApiKeyStore.set(ServiceLocator.appContext, apiKey.trim())
                        saved = true
                    }
                }) { Text(if (saved) "Saved ✓" else "Save", color = Green) }
                Text(
                    "Works with OpenAI, OpenRouter, Groq, Together, Ollama (http://localhost:11434/v1) and any OpenAI-compatible endpoint. Your key is encrypted with the Android Keystore and never leaves the device.",
                    style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted,
                )
            }
        }

        Spacer(Modifier.height(12.dp))
        SectionRow("Voice", "TTS + SPEECH")
        Spacer(Modifier.height(8.dp))
        GlassCard {
            Column(Modifier.padding(15.dp)) {
                Row {
                    Column(Modifier.weight(1f)) {
                        Text("Speak answers aloud", style = com.personalai.app.ui.theme.VictorTypography.titleSmall, color = Fg)
                        Text("Uses the device text-to-speech engine.", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
                    }
                    SilverSwitch(checked = ttsEnabled, onCheckedChange = {
                        ttsEnabled = it
                        CoroutineScope(Dispatchers.Main.immediate).launch { s.setTtsEnabled(it) }
                    })
                }
                Spacer(Modifier.height(8.dp))
                Text("Speech speed: ${"%.1f".format(ttsRate)}×", style = com.personalai.app.ui.theme.VictorTypography.labelLarge, color = Fg)
                Slider(
                    value = ttsRate, onValueChange = {
                        ttsRate = it
                        ServiceLocator.voice.setTtsRate(it)
                        CoroutineScope(Dispatchers.Main.immediate).launch { s.setTtsRate(it) }
                    },
                    valueRange = 0.5f..2.0f,
                    colors = SliderDefaults.colors(thumbColor = Color(0xFFDCE2E8), activeTrackColor = Green),
                )
            }
        }

        Spacer(Modifier.height(12.dp))
        SectionRow("Assistant", "BEHAVIOUR")
        Spacer(Modifier.height(8.dp))
        GlassCard {
            Column(Modifier.padding(15.dp)) {
                SettingField("Personality hint", personality) { personality = it }
                Spacer(Modifier.height(10.dp))
                ToggleRow("Offline mode", "Use only local tools; no network AI.") {
                    offlineMode = it
                    CoroutineScope(Dispatchers.Main.immediate).launch { s.setOfflineMode(it) }
                }
                ToggleRow("Data saver", "Shorter replies, less mobile data.") {
                    dataSaver = it
                    CoroutineScope(Dispatchers.Main.immediate).launch { s.setDataSaver(it) }
                }
            }
        }

        Spacer(Modifier.height(12.dp))
        SectionRow("Privacy and data", "YOUR CONTROL")
        Spacer(Modifier.height(8.dp))
        GlassCard {
            Column(Modifier.padding(15.dp)) {
                Text(
                    "Delete conversation history",
                    style = com.personalai.app.ui.theme.VictorTypography.labelLarge,
                    color = Color(0xFFF09A91),
                    modifier = Modifier.padding(vertical = 6.dp),
                )
                androidx.compose.material3.TextButton(onClick = {
                    CoroutineScope(Dispatchers.IO).launch {
                        ServiceLocator.database.conversationDao().clearConversations()
                    }
                }) { Text("Delete all chats", color = Color(0xFFF09A91)) }
                Text(
                    "Clear long-term memory",
                    style = com.personalai.app.ui.theme.VictorTypography.labelLarge,
                    color = Color(0xFFF09A91),
                    modifier = Modifier.padding(vertical = 6.dp),
                )
                androidx.compose.material3.TextButton(onClick = {
                    CoroutineScope(Dispatchers.IO).launch {
                        ServiceLocator.database.memoryDao().clear()
                    }
                }) { Text("Forget everything remembered", color = Color(0xFFF09A91)) }
                Text("Passwords, PINs, OTPs and banking credentials are never stored in memory.", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
            }
        }
        Spacer(Modifier.height(24.dp))
    }
}

@Composable
fun ToggleRow(title: String, subtitle: String, initial: Boolean = false, onChange: (Boolean) -> Unit) {
    var checked by remember { mutableStateOf(initial) }
    Row(Modifier.fillMaxWidth()) {
        Column(Modifier.weight(1f)) {
            Text(title, style = com.personalai.app.ui.theme.VictorTypography.titleSmall, color = Fg)
            Text(subtitle, style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
        }
        SilverSwitch(checked = checked, onCheckedChange = { checked = it; onChange(it) })
    }
}

@Composable
fun SettingField(label: String, value: String, onChange: (String) -> Unit) {
    Column(Modifier.padding(vertical = 6.dp)) {
        Text(label, style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
        Spacer(Modifier.height(4.dp))
        BasicTextField(
            value = value,
            onValueChange = onChange,
            textStyle = TextStyle(fontSize = 13.sp, color = Fg),
            modifier = Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(12.dp))
                .padding(10.dp),
        )
        Spacer(Modifier.height(2.dp))
        androidx.compose.foundation.layout.Box(
            Modifier
                .fillMaxWidth()
                .height(1.dp)
                .padding(0.dp),
        )
    }
}
