package com.personalai.app.ui.components

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.drawscope.translate
import androidx.compose.ui.graphics.drawscope.withTransform
import com.personalai.app.core.voice.OrbState
import com.personalai.app.ui.theme.Blue
import com.personalai.app.ui.theme.ErrorRed
import com.personalai.app.ui.theme.Gold
import com.personalai.app.ui.theme.Green
import kotlin.math.cos
import kotlin.math.sin

fun auraColor(state: OrbState): Color = when (state) {
    OrbState.IDLE -> Color(0xFFAEBDCE)
    OrbState.LISTENING -> Green
    OrbState.THINKING -> Gold
    OrbState.SPEAKING -> Color(0xFFCFE0EE)
    OrbState.EXECUTING -> Blue
    OrbState.ERROR -> ErrorRed
}

@Composable
fun VictorOrb(state: OrbState, modifier: Modifier = Modifier) {
    val transition = rememberInfiniteTransition(label = "orb")
    val floatT by transition.animateFloat(
        initialValue = -1f, targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(3000, easing = LinearEasing), RepeatMode.Reverse),
        label = "float",
    )
    val spin by transition.animateFloat(
        initialValue = 0f, targetValue = 360f,
        animationSpec = infiniteRepeatable(tween(22000, easing = LinearEasing), RepeatMode.Restart),
        label = "spin",
    )
    val spin2 by transition.animateFloat(
        initialValue = 360f, targetValue = 0f,
        animationSpec = infiniteRepeatable(tween(28000, easing = LinearEasing), RepeatMode.Restart),
        label = "spin2",
    )
    val sheen by transition.animateFloat(
        initialValue = -0.35f, targetValue = 0.35f,
        animationSpec = infiniteRepeatable(tween(3500, easing = LinearEasing), RepeatMode.Reverse),
        label = "sheen",
    )
    val pulse by transition.animateFloat(
        initialValue = 0f, targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(1100, easing = LinearEasing), RepeatMode.Reverse),
        label = "pulse",
    )

    val aura = auraColor(state)
    val pulseBoost = when (state) {
        OrbState.LISTENING, OrbState.SPEAKING, OrbState.EXECUTING -> 0.15f * pulse
        else -> 0f
    }

    Box(modifier = modifier.aspectRatio(1f), contentAlignment = Alignment.Center) {
        Canvas(Modifier.fillMaxSize()) {
            val w = size.width
            val h = size.height
            val cx = w / 2f
            val cy = h / 2f + floatT * w * 0.018f
            val r = w * 0.38f

            drawOval(
                brush = Brush.radialGradient(
                    colors = listOf(Color.Transparent, aura.copy(alpha = 0.10f + pulseBoost), Color.Transparent),
                    center = Offset(cx, cy),
                    radius = r * 1.9f,
                ),
                topLeft = Offset(cx - r * 1.9f, cy - r * 1.35f),
                size = Size(r * 3.8f, r * 2.7f),
            )

            rotate(degrees = -28f + spin * 0f, pivot = Offset(cx, cy)) {
                withTransform({ rotate(spin, pivot = Offset(cx, cy)) }) {
                    drawEllipseStroke(cx, cy, r * 1.32f, r * 0.9f, Color.White.copy(alpha = 0.11f))
                }
            }
            withTransform({ rotate(spin2, pivot = Offset(cx, cy)) }) {
                drawEllipseStroke(cx, cy, r * 1.18f, r * 0.62f, Color.White.copy(alpha = 0.08f))
            }

            drawCircle(
                brush = Brush.radialGradient(
                    colors = listOf(
                        Color(0xFFFFFFFF),
                        Color(0xFFEEF2F5),
                        Color(0xFFBAC3CC),
                        Color(0x00BAC3CC),
                    ),
                    center = Offset(cx - r * 0.42f, cy - r * 0.62f),
                    radius = r * 1.1f,
                ),
                radius = r * 0.30f,
                center = Offset(cx - r * 0.35f, cy - r * 0.55f),
            )

            drawCircle(
                brush = Brush.radialGradient(
                    colorStops = arrayOf(
                        0.00f to Color(0xFFF6F8FA),
                        0.13f to Color(0xFFD5DCE2),
                        0.30f to Color(0xFF89949E),
                        0.42f to Color(0xFFE5E9ED),
                        0.56f to Color(0xFF79848E),
                        0.69f to Color(0xFFDCE2E7),
                        0.84f to Color(0xFF46515C),
                        1.00f to Color(0xFFCBD3DB),
                    ),
                    center = Offset(cx - r * 0.2f, cy - r * 0.35f),
                    radius = r * 1.15f,
                ),
                radius = r,
                center = Offset(cx, cy),
            )

            drawCircle(
                brush = Brush.radialGradient(
                    colors = listOf(Color(0x001C232B), Color(0xFF303944).copy(alpha = 0.55f), Color.Transparent),
                    center = Offset(cx + r * 0.35f, cy + r * 0.5f),
                    radius = r * 0.9f,
                ),
                radius = r,
                center = Offset(cx, cy),
            )

            val sheenAngle = -21f + sheen * 14f
            withTransform({ rotate(sheenAngle, pivot = Offset(cx, cy)); translate(cx - r * 1.4f, cy) }) {
                drawRoundRect(
                    brush = Brush.verticalGradient(
                        listOf(Color.Transparent, Color.White.copy(alpha = 0.55f), Color.Transparent),
                    ),
                    topLeft = Offset(r * 0.9f, -r),
                    size = Size(r * 0.28f, r * 2f),
                    cornerRadius = androidx.compose.ui.geometry.CornerRadius(r * 0.14f),
                )
            }

            withTransform({ rotate(-24f, pivot = Offset(cx, cy)) }) {
                drawEllipseStroke(cx, cy, r * 0.86f, r * 0.32f, Color.White.copy(alpha = 0.30f))
            }

            drawCircle(
                brush = Brush.radialGradient(
                    listOf(Color.White, Color(0xFFE8EDF2), Color(0xFFA8B3BE), Color(0xFF58636E)),
                    center = Offset(cx - r * 0.08f, cy - r * 0.08f),
                ),
                radius = r * 0.26f * (1f + pulseBoost),
                center = Offset(cx - r * 0.1f, cy - r * 0.12f),
                alpha = 0.48f,
            )

            drawCircle(
                brush = Brush.radialGradient(listOf(Color.Transparent, aura.copy(alpha = 0.25f + pulseBoost), Color.Transparent)),
                radius = r * 1.12f,
                center = Offset(cx, cy),
            )
        }
    }
}

private fun androidx.compose.ui.graphics.drawscope.DrawScope.drawEllipseStroke(
    cx: Float, cy: Float, rx: Float, ry: Float, color: Color,
) {
    val path = Path()
    val steps = 60
    for (i in 0..steps) {
        val angle = i / steps.toFloat() * 2f * Math.PI.toFloat()
        val x = cx + rx * cos(angle)
        val y = cy + ry * sin(angle)
        if (i == 0) path.moveTo(x, y) else path.lineTo(x, y)
    }
    drawPath(path, color, style = Stroke(width = 1.5f, cap = StrokeCap.Round))
}
