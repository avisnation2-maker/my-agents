package com.personalai.app.ui.screens

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.personalai.app.di.ServiceLocator
import com.personalai.app.ui.components.Eyebrow
import com.personalai.app.ui.components.GlassCard
import com.personalai.app.ui.theme.Fg
import com.personalai.app.ui.theme.Muted

@Composable
fun ActivityScreen() {
    val activity by ServiceLocator.database.activityDao().recent(60).collectAsState(initial = emptyList())
    Column(Modifier.padding(horizontal = 18.dp)) {
        Spacer(Modifier.height(14.dp))
        Eyebrow("YOUR ASSISTANT")
        Text("Activity", style = com.personalai.app.ui.theme.VictorTypography.headlineMedium, color = Fg)
        Text("A simple view of what your assistant has been doing.", style = com.personalai.app.ui.theme.VictorTypography.bodyMedium, color = Muted)
        Spacer(Modifier.height(12.dp))
        GlassCard {
            if (activity.isEmpty()) {
                Text("No activity yet. Your actions will appear here once features are used.", modifier = Modifier.padding(15.dp), style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
            } else {
                LazyColumn {
                    items(activity) { entry ->
                        Row(Modifier.padding(horizontal = 14.dp, vertical = 12.dp)) {
                            ModeIcon(if (entry.kind == "tool") "⚙" else "💬")
                            Spacer(Modifier.width(10.dp))
                            Column {
                                Text(entry.detail, style = com.personalai.app.ui.theme.VictorTypography.labelLarge, color = Fg)
                                Text("${entry.kind} · ${formatTime(entry.createdAt)}", style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
                            }
                        }
                    }
                }
            }
        }
    }
}
