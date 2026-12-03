package com.personalai.app.core.voice

import android.app.Notification
import android.app.Service
import android.content.Intent
import android.os.IBinder
import androidx.core.app.NotificationCompat
import com.personalai.app.MainActivity
import com.personalai.app.R
import com.personalai.app.core.scheduling.TaskScheduler
import com.personalai.app.di.ServiceLocator

class VoiceSessionService : Service() {
    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val title = intent?.getStringExtra(TaskScheduler.EXTRA_TITLE) ?: getString(R.string.voice_session_title)
        val notification: Notification = NotificationCompat.Builder(this, TaskScheduler.CHANNEL_CALLS)
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setContentTitle(title)
            .setContentText("Voice conversation in progress")
            .setOngoing(true)
            .setContentIntent(
                android.app.PendingIntent.getActivity(
                    this, 0,
                    Intent(this, MainActivity::class.java),
                    android.app.PendingIntent.FLAG_IMMUTABLE,
                )
            )
            .build()
        startForeground(2001, notification)
        return START_STICKY
    }
}
