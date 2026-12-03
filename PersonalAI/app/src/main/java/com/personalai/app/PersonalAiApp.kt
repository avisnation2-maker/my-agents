package com.personalai.app

import android.app.Application
import com.personalai.app.core.files.FileIntelligence
import com.personalai.app.core.scheduling.TaskScheduler
import com.personalai.app.di.ServiceLocator
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

class PersonalAiApp : Application() {
    val appScope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    override fun onCreate() {
        super.onCreate()
        ServiceLocator.init(this)
        FileIntelligence.initPdfBox(this)
        TaskScheduler.createChannels(this)
        appScope.launch { ServiceLocator.scheduler.restorePersisted() }
    }
}
