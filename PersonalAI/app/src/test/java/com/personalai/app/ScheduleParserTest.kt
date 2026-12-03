package com.personalai.app

import com.personalai.app.core.scheduling.ScheduleParser
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.ZoneId
import java.time.ZonedDateTime

class ScheduleParserTest {

    private val now: ZonedDateTime = ZonedDateTime.of(2025, 6, 10, 12, 0, 0, 0, ZoneId.of("UTC"))

    @Test
    fun `parses tomorrow at 8 am`() {
        val parsed = ScheduleParser.parse("Call me tomorrow at 8 AM to discuss the project", now)
        assertNotNull(parsed)
        assertEquals(2025, java.time.Instant.ofEpochMilli(parsed!!.triggerAt).atZone(ZoneId.of("UTC")).year)
        val expected = now.toLocalDate().plusDays(1).atTime(8, 0).atZone(now.zone)
        assertEquals(expected.toInstant().toEpochMilli(), parsed.triggerAt)
        assertEquals(0L, parsed.repeatMinutes)
        assertTrue(parsed.title.contains("discuss", ignoreCase = true))
        assertTrue(!parsed.title.contains("call me", ignoreCase = true))
    }

    @Test
    fun `parses every morning recurring`() {
        val parsed = ScheduleParser.parse("Remind me every morning at 7:30 to check my orders", now)
        assertNotNull(parsed)
        assertEquals(java.util.concurrent.TimeUnit.DAYS.toMinutes(1), parsed!!.repeatMinutes)
        val triggerTime = java.time.Instant.ofEpochMilli(parsed.triggerAt).atZone(now.zone)
        assertEquals(7, triggerTime.hour)
        assertEquals(30, triggerTime.minute)
    }

    @Test
    fun `parses in two hours`() {
        val parsed = ScheduleParser.parse("Remind me in 2 hours", now)
        assertNotNull(parsed)
        assertEquals(now.plusHours(2).toInstant().toEpochMilli(), parsed!!.triggerAt)
    }

    @Test
    fun `parses every friday`() {
        val parsed = ScheduleParser.parse("Research smartphone prices every Friday at 9 AM", now)
        assertNotNull(parsed)
        assertEquals(java.util.concurrent.TimeUnit.DAYS.toMinutes(7), parsed!!.repeatMinutes)
        val trigger = java.time.Instant.ofEpochMilli(parsed.triggerAt).atZone(now.zone)
        assertEquals(java.time.DayOfWeek.FRIDAY, trigger.dayOfWeek)
        assertEquals(9, trigger.hour)
    }

    @Test
    fun `rolls past times to next day`() {
        val parsed = ScheduleParser.parse("Remind me at 3 AM", now.withHour(10))
        assertNotNull(parsed)
        val trigger = java.time.Instant.ofEpochMilli(parsed!!.triggerAt).atZone(now.zone)
        assertEquals(3, trigger.hour)
        assertTrue(trigger.toInstant().toEpochMilli() > now.withHour(10).toInstant().toEpochMilli())
        assertNull(ScheduleParser.parse("hello world"))
    }
}
