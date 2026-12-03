package com.personalai.app.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

private val DarkScheme = darkColorScheme(
    primary = Green,
    onPrimary = Bg,
    secondary = Gold,
    background = Bg,
    onBackground = Fg,
    surface = Bg,
    onSurface = Fg,
    surfaceVariant = GlassTop,
    onSurfaceVariant = Muted,
    outline = Line,
    error = ErrorRed,
)

val VictorTypography = Typography(
    headlineLarge = TextStyle(fontSize = 33.sp, fontWeight = FontWeight(650), letterSpacing = (-1.6).sp, lineHeight = 35.sp),
    headlineMedium = TextStyle(fontSize = 27.sp, fontWeight = FontWeight(650), letterSpacing = (-1.1).sp),
    titleMedium = TextStyle(fontSize = 13.sp, fontWeight = FontWeight(650)),
    titleSmall = TextStyle(fontSize = 12.sp, fontWeight = FontWeight(650)),
    bodyMedium = TextStyle(fontSize = 12.sp, lineHeight = 19.sp, color = Muted),
    bodySmall = TextStyle(fontSize = 10.sp, lineHeight = 15.sp, color = Muted),
    labelLarge = TextStyle(fontSize = 11.sp, fontWeight = FontWeight(600)),
    labelSmall = TextStyle(fontSize = 10.sp, fontWeight = FontWeight(650), letterSpacing = 2.2.sp),
)

@Composable
fun PersonalAiTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = DarkScheme, typography = VictorTypography, content = content)
}
