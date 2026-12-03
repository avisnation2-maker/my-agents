package com.personalai.app.core.scheduling

import android.app.AlarmManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.Worker
import androidx.work.WorkerParameters
import androidx.work.workDataOf
import com.personalai.app.R
import com.personalai.app.core.memory.AppDatabase
import com.personalai.app.core.memory.ScheduledTaskEntity
import com.personalai.app.di.ServiceLocator
import java.util.UUID
import java.util.concurrent.TimeUnit

class TaskScheduler(private val context: Context) {

    companion object {
        const val CHANNEL_CALLS = "scheduled_calls"
        const val CHANNEL_TASKS = "tasks"
        const val EXTRA_TASK_ID = "task_id"
        const val EXTRA_KIND = "kind"
        const val EXTRA_TITLE = "title"

        fun createChannels(context: Context) {
            val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            nm.createNotificationChannel(
                NotificationChannel(CHANNEL_CALLS, context.getString(R.string.scheduled_call_channel), NotificationManager.IMPORTANCE_HIGH).apply {
                    setBypassDnd(false)
                }
            )
            nm.createNotificationChannel(
                NotificationChannel(CHANNEL_TASKS, context.getString(R.string.task_channel), NotificationManager.IMPORTANCE_DEFAULT)
            )
        }
    }

    private fun alarmManager(): AlarmManager =
        context.getSystemService(Context.ALARM_SERVICE) as AlarmManager

    fun canScheduleExact(): Boolean =
        Build.VERSION.SDK_INT < 31 || alarmManager().canScheduleExactAlarms()

    suspend fun schedule(task: ScheduledTaskEntity): Boolean {
        val dao = AppDatabase.get(context).scheduledTaskDao()
        dao.upsert(task)
        return armAlarm(task)
    }

    private fun armAlarm(task: ScheduledTaskEntity): Boolean {
        if (task.triggerAt <= System.currentTimeMillis()) return false
        val intent = Intent(context, ScheduledCallReceiver::class.java).apply {
            action = "com.personalai.app.TASK_FIRE"
            putExtra(EXTRA_TASK_ID, task.id)
            putExtra(EXTRA_KIND, task.kind)
            putExtra(EXTRA_TITLE, task.title)
        }
        val pending = PendingIntent.getBroadcast(
            context, task.id.hashCode(), intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        return runCatching {
            if (canScheduleExact()) {
                alarmManager().setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, task.triggerAt, pending)
            } else {
                alarmManager().setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, task.triggerAt, pending)
            }
            true
        }.getOrDefault(false)
    }

    suspend fun cancel(taskId: String) {
        val dao = AppDatabase.get(context).scheduledTaskDao()
        dao.deactivate(taskId)
        val intent = Intent(context, ScheduledCallReceiver::class.java)
        val pending = PendingIntent.getBroadcast(context, taskId.hashCode(), intent, PendingIntent.FLAG_NO_CREATE or PendingIntent.FLAG_IMMUTABLE)
        pending?.let { alarmManager().cancel(it) }
    }

    suspend fun restorePersisted() {
        AppDatabase.get(context).scheduledTaskDao().activeOnce().forEach { armAlarm(it) }
    }
}

class ScheduledCallReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val taskId = intent.getStringExtra(TaskScheduler.EXTRA_TASK_ID) ?: return
        val kind = intent.getStringExtra(TaskScheduler.EXTRA_KIND) ?: "reminder"
        val title = intent.getStringExtra(TaskScheduler.EXTRA_TITLE) ?: "Scheduled session"
        TaskScheduler.createChannels(context)
        goAsync().let { pendingResult ->
            val work = OneTimeWorkRequestBuilder<TaskFireWorker>()
                .setInputData(workDataOf(TaskScheduler.EXTRA_TASK_ID to taskId, TaskScheduler.EXTRA_KIND to kind, TaskScheduler.EXTRA_TITLE to title))
                .setBackoffCriteria(androidx.work.BackoffPolicy.LINEAR, 30, TimeUnit.SECONDS)
                .build()
            WorkManager.getInstance(context).enqueue(work)
            pendingResult.finish()
        }
    }
}

class TaskFireWorker(context: Context, params: WorkerParameters) : Worker(context, params) {
    override fun doWork(): Result {
        val taskId = inputData.getString(TaskScheduler.EXTRA_TASK_ID) ?: return Result.failure()
        val kind = inputData.getString(TaskScheduler.EXTRA_KIND) ?: "reminder"
        val title = inputData.getString(TaskScheduler.EXTRA_TITLE) ?: "Scheduled task"
        postNotification(applicationContext, kind, title, taskId)
        return Result.success()
    }

    private fun postNotification(context: Context, kind: String, title: String, taskId: String) {
        val open = Intent(context, com.personalai.app.MainActivity::class.java).apply {
            putExtra(TaskScheduler.EXTRA_TASK_ID, taskId)
            putExtra(TaskScheduler.EXTRA_KIND, kind)
            putExtra(TaskScheduler.EXTRA_TITLE, title)
            putExtra("start_voice_session", kind == "call")
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP
        }
        val fullScreen = PendingIntent.getActivity(
            context, taskId.hashCode(), open,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val channel = if (kind == "call") TaskScheduler.CHANNEL_CALLS else TaskScheduler.CHANNEL_TASKS
        val notification = NotificationCompat.Builder(context, channel)
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setContentTitle(title)
            .setContentText(if (kind == "call") "Tap to start your voice conversation." else "Scheduled task is due.")
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setCategory(NotificationCompat.CATEGORY_CALL)
            .setFullScreenIntent(fullScreen, true)
            .setContentIntent(fullScreen)
            .setAutoCancel(true)
            .build()
        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as android.app.NotificationManager
        nm.notify(taskId.hashCode(), notification)
    }
}

class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != Intent.ACTION_BOOT_COMPLETED) return
        goAsync().let { pending ->
            val work = OneTimeWorkRequestBuilder<RestoreWorker>().build()
            WorkManager.getInstance(context).enqueue(work)
            pending.finish()
        }
    }
}

class RestoreWorker(context: Context, params: WorkerParameters) : Worker(context, params) {
    override fun doWork(): Result {
        TaskScheduler.createChannels(applicationContext)
        return Result.success()
    }
}

object ScheduleParser {
    data class Parsed(val triggerAt: Long, val repeatMinutes: Long, val title: String)

    private val DAYS = mapOf(
        "monday" to java.time.DayOfWeek.MONDAY, "tuesday" to java.time.DayOfWeek.TUESDAY,
        "wednesday" to java.time.DayOfWeek.WEDNESDAY, "thursday" to java.time.DayOfWeek.THURSDAY,
        "friday" to java.time.DayOfWeek.FRIDAY, "saturday" to java.time.DayOfWeek.SATURDAY,
        "sunday" to java.time.DayOfWeek.SUNDAY,
    )

    fun parse(text: String, now: java.time.ZonedDateTime = java.time.ZonedDateTime.now()): Parsed? {
        val lower = text.lowercase().replace(",", " ")
        var time = now
        var repeatMinutes = 0L
        var title = text.trim()

        val timeRegex = Regex("""(\d{1,2})(?::(\d{2}))?\s*(am|pm)?""")
        val inMatch = Regex("""in (\d+) (minute|hour|day)s?""").find(lower)
        val atMatch = Regex("""(?:at|by) (\d{1,2})(?::(\d{2}))?\s*(am|pm)?""").find(lower)
        val tomorrow = lower.contains("tomorrow")
        val everyMorning = lower.contains("every morning") || (lower.contains("every day") && lower.contains("morning"))
        val daily = lower.contains("every day") || lower.contains("daily")
        val weekly = Regex("""every (monday|tuesday|wednesday|thursday|friday|saturday|sunday)""").find(lower)

        if (inMatch != null) {
            val amount = inMatch.groupValues[1].toLongOrNull() ?: return null
            time = when (inMatch.groupValues[2]) {
                "minute" -> now.plusMinutes(amount)
                "hour" -> now.plusHours(amount)
                "day" -> now.plusDays(amount)
                else -> return null
            }
        } else if (everyMorning) {
            val tm = timeRegex.find(lower.substringAfter("at")) ?: timeRegex.find(lower)
            val hour = tm?.groupValues?.get(1)?.toIntOrNull() ?: 8
            val minute = tm?.groupValues?.get(2)?.toIntOrNull() ?: 0
            val pm = tm?.groupValues?.get(3) == "pm"
            var next = now.toLocalDate().atTime(adjust24(hour, pm, tm?.groupValues?.get(3)), minute)
            if (next.atZone(now.zone).toInstant().toEpochMilli() <= now.toInstant().toEpochMilli()) {
                next = next.plusDays(1)
            }
            time = next.atZone(now.zone)
            repeatMinutes = TimeUnit.DAYS.toMinutes(1)
        } else if (weekly != null) {
            val tm = atMatch
            val hour = tm?.groupValues?.get(1)?.toIntOrNull() ?: 9
            val minute = tm?.groupValues?.get(2)?.toIntOrNull() ?: 0
            val pm = tm?.groupValues?.get(3) == "pm"
            var next = now.toLocalDate().with(java.time.temporal.TemporalAdjusters.next(DAYS[weekly.groupValues[1]]!!))
                .atTime(adjust24(hour, pm, tm?.groupValues?.get(3)), minute)
            time = next.atZone(now.zone)
            repeatMinutes = TimeUnit.DAYS.toMinutes(7)
        } else if (atMatch != null || tomorrow) {
            val tm = atMatch
            val hour = tm?.groupValues?.get(1)?.toIntOrNull() ?: 9
            val minute = tm?.groupValues?.get(2)?.toIntOrNull() ?: 0
            val pm = tm?.groupValues?.get(3) == "pm"
            var next = now.toLocalDate().atTime(adjust24(hour, pm, tm?.groupValues?.get(3)), minute)
            if (tomorrow) next = next.plusDays(1)
            else if (next.atZone(now.zone).toInstant().toEpochMilli() <= now.toInstant().toEpochMilli()) next = next.plusDays(1)
            time = next.atZone(now.zone)
            if (daily) repeatMinutes = TimeUnit.DAYS.toMinutes(1)
        } else if (daily) {
            time = now.toLocalDate().atTime(9, 0).atZone(now.zone).let {
                if (it.toInstant().toEpochMilli() <= now.toInstant().toEpochMilli()) it.plusDays(1) else it
            }
            repeatMinutes = TimeUnit.DAYS.toMinutes(1)
        } else {
            return null
        }

        val trigger = time.toInstant().toEpochMilli()
        if (trigger <= now.toInstant().toEpochMilli()) return null
        title = title.replace(Regex("""(?i)(remind me to|remind me|call me|schedule (a )?(call|conversation)( with me)?|every (morning|day)|tomorrow|at \d{1,2}(:\d{2})?\s*(am|pm)?|in \d+ (minute|hour|day)s?|daily)"""), " ")
            .replace(Regex("\\s+"), " ").trim().ifBlank { "Scheduled task" }
        return Parsed(trigger, repeatMinutes, title)
    }

    private fun adjust24(hour: Int, pm: Boolean, suffix: String?): Int = when {
        suffix == null -> hour
        pm && hour != 12 -> hour + 12
        !pm && hour == 12 -> 0
        else -> hour
    }
}
