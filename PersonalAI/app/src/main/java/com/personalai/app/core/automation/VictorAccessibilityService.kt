package com.personalai.app.core.automation

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.graphics.Path
import android.graphics.Rect
import android.os.Build
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

class VictorAccessibilityService : AccessibilityService() {

    companion object {
        @Volatile var instance: VictorAccessibilityService? = null
            private set
        fun isConnected(): Boolean = instance != null
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    override fun onDestroy() {
        instance = null
        super.onDestroy()
    }

    override fun onInterrupt() {}

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {}

    fun readScreen(maxChars: Int = 4000): String {
        val root = rootInActiveWindow ?: return "No active window content available."
        val sb = StringBuilder()
        fun walk(node: AccessibilityNodeInfo, depth: Int) {
            if (sb.length > maxChars || depth > 30) return
            val text = node.text?.toString()?.trim()
            val desc = node.contentDescription?.toString()?.trim()
            if (!text.isNullOrBlank() || !desc.isNullOrBlank()) {
                val cls = node.className?.toString()?.substringAfterLast('.') ?: ""
                val label = listOfNotNull(text, desc?.let { "[$it]" }).joinToString(" ")
                val box = Rect().also { node.getBoundsInScreen(it) }
                sb.appendLine("$cls '$label' @(${box.centerX()},${box.centerY()}) id=${node.viewIdResourceName ?: "-"}")
            }
            for (i in 0 until node.childCount) {
                node.getChild(i)?.let { walk(it, depth + 1); it.recycle() }
            }
        }
        walk(root, 0)
        root.recycle()
        return sb.toString().ifBlank { "No readable content on the current screen." }
    }

    fun tap(x: Int, y: Int): Boolean {
        if (Build.VERSION.SDK_INT < 24) return false
        val path = Path().apply { moveTo(x.toFloat(), y.toFloat()) }
        val gesture = GestureDescription.Builder()
            .addStroke(GestureDescription.StrokeDescription(path, 0, 40))
            .build()
        return dispatchGesture(gesture, null, null)
    }

    fun scrollDown(): Boolean {
        if (Build.VERSION.SDK_INT < 24) return false
        val metrics = resources.displayMetrics
        val path = Path().apply {
            moveTo((metrics.widthPixels / 2).toFloat(), (metrics.heightPixels * 0.7f))
            lineTo((metrics.widthPixels / 2).toFloat(), (metrics.heightPixels * 0.3f))
        }
        val gesture = GestureDescription.Builder()
            .addStroke(GestureDescription.StrokeDescription(path, 0, 220))
            .build()
        return dispatchGesture(gesture, null, null)
    }

    fun enterText(text: String): Boolean {
        val focus = rootInActiveWindow?.findFocus(AccessibilityNodeInfo.FOCUS_INPUT) ?: return false
        val args = android.os.Bundle()
        args.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, text)
        val ok = focus.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
        focus.recycle()
        return ok
    }
}
