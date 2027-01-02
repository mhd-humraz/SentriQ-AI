package com.sentriq.sentriq_citizen

import android.app.*
import android.content.Intent
import android.os.Build
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage

class DrillService : FirebaseMessagingService() {
    override fun onMessageReceived(message: RemoteMessage) {
        val prefs = getSharedPreferences("drills", MODE_PRIVATE)
        if (!prefs.getBoolean("enabled", false) || message.data["kind"] != "drill_refresh") return
        val manager = getSystemService(NotificationManager::class.java)
        if (!manager.areNotificationsEnabled()) return
        val builder = if (Build.VERSION.SDK_INT >= 26) {
            manager.createNotificationChannel(NotificationChannel("drills", "Campus drills", NotificationManager.IMPORTANCE_DEFAULT))
            Notification.Builder(this, "drills").setTimeoutAfter(30000)
        } else Notification.Builder(this)
        val copy = when (prefs.getString("language", "en")) {
            "ml" -> "പരിശീലന അറിയിപ്പ് മാറി. വീണ്ടും പരിശോധിക്കുക."
            "hi" -> "अभ्यास अपडेट हुआ। फिर जाँचें।"
            else -> "Campus drill updated. Open to check your zone."
        }
        val intent = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java)
            .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP), PendingIntent.FLAG_IMMUTABLE)
        try {
            manager.notify(71, builder.setSmallIcon(android.R.drawable.ic_dialog_info)
                .setContentTitle("SentriQ · TEST").setContentText(copy)
                .setContentIntent(intent).setAutoCancel(true).build())
        } catch (_: SecurityException) { /* Permission revoked during delivery. */ }
    }
}
