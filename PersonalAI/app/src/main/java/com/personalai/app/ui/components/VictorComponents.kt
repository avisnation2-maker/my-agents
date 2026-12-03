package com.personalai.app.ui.components

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.composed
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.unit.dp
import com.personalai.app.ui.theme.GlassTop
import com.personalai.app.ui.theme.Green
import com.personalai.app.ui.theme.Line
import com.personalai.app.ui.theme.Muted

@Composable
fun GlassCard(
    modifier: Modifier = Modifier,
    cornerRadius: Int = 20,
    content: @Composable () -> Unit,
) {
    Box(
        modifier = modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(cornerRadius.dp))
            .background(Brush.linearGradient(listOf(GlassTop, com.personalai.app.ui.theme.GlassBottom), start = Offset(0f, 0f), end = Offset(600f, 600f)))
            .border(1.dp, Line, RoundedCornerShape(cornerRadius.dp)),
    ) {
        content()
    }
}

@Composable
fun Eyebrow(text: String, modifier: Modifier = Modifier) {
    Text(
        text = text.uppercase(),
        style = com.personalai.app.ui.theme.VictorTypography.labelSmall,
        color = Color(0xFF96A3B1),
        modifier = modifier,
    )
}

@Composable
fun StatusLed(modifier: Modifier = Modifier, color: Color = Green) {
    Box(
        modifier = modifier
            .size(8.dp)
            .clip(CircleShape)
            .background(color)
            .graphicsLayer { shadowElevation = 12f },
    )
}

@Composable
fun WaveBars(modifier: Modifier = Modifier, active: Boolean, color: Color = Color(0xFFA9B6C5)) {
    val transition = rememberInfiniteTransition(label = "waves")
    val phase by transition.animateFloat(
        initialValue = 0f, targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(1000, easing = LinearEasing), RepeatMode.Restart),
        label = "phase",
    )
    Row(
        modifier = modifier.height(27.dp),
        horizontalArrangement = Arrangement.spacedBy(3.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        repeat(19) { i ->
            val delay = (i * 37) % 100 / 100f
            val local = ((phase + delay) % 1f)
            val scale = if (active) 0.5f + 1.9f * kotlin.math.sin(local * Math.PI).toFloat().coerceAtLeast(0.05f) else 0.5f
            Box(
                Modifier
                    .width(2.dp)
                    .height(5.dp * scale)
                    .clip(RoundedCornerShape(4.dp))
                    .background(color.copy(alpha = if (active) 0.9f else 0.5f)),
            )
        }
    }
}

@Composable
fun SectionRow(title: String, trailing: String, modifier: Modifier = Modifier) {
    Row(
        modifier = modifier
            .fillMaxWidth()
            .padding(horizontal = 1.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(title, style = com.personalai.app.ui.theme.VictorTypography.titleMedium, color = com.personalai.app.ui.theme.Fg)
        Text(trailing, style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Muted)
    }
}

@Composable
fun Pill(text: String, modifier: Modifier = Modifier) {
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(10.dp))
            .background(Green.copy(alpha = 0.08f))
            .border(1.dp, Green.copy(alpha = 0.27f), RoundedCornerShape(10.dp))
            .padding(horizontal = 9.dp, vertical = 7.dp),
    ) {
        Text(text, style = com.personalai.app.ui.theme.VictorTypography.bodySmall, color = Color(0xFFA9F3C8))
    }
}

@Composable
fun SilverSwitch(checked: Boolean, onCheckedChange: (Boolean) -> Unit, modifier: Modifier = Modifier) {
    Box(
        modifier = modifier
            .width(42.dp)
            .height(25.dp)
            .clip(RoundedCornerShape(20.dp))
            .background(if (checked) Color(0xFF5E9D7E) else Color(0xFF333A42))
            .border(1.dp, Line, RoundedCornerShape(20.dp))
            .padding(3.dp),
        contentAlignment = if (checked) Alignment.CenterEnd else Alignment.CenterStart,
    ) {
        Box(
            Modifier
                .size(17.dp)
                .clip(CircleShape)
                .background(if (checked) Color(0xFFF1FFF7) else Color(0xFFDCE2E8)),
        )
        Box(
            Modifier
                .fillMaxWidth()
                .height(25.dp)
                .clip(RoundedCornerShape(20.dp))
                .androidClickable { onCheckedChange(!checked) },
        )
    }
}

fun Modifier.androidClickable(onClick: () -> Unit): Modifier = composed {
    clickable(
        interactionSource = remember { MutableInteractionSource() },
        indication = null,
        onClick = onClick,
    )
}
