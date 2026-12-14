package com.plaintxtoffice.plainrss

import com.plaintxtoffice.plainrss.ui.AboutLink
import com.plaintxtoffice.plainrss.ui.FEEDBACK_ADDRESS
import com.plaintxtoffice.plainrss.ui.FEEDBACK_WEB_FORM_URL
import com.plaintxtoffice.plainrss.ui.feedbackEmailBody
import com.plaintxtoffice.plainrss.ui.formatAppVersion
import com.plaintxtoffice.plainrss.ui.formatDeviceSummary
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class FeedbackTest {
  private val summary = formatDeviceSummary(
    appName = "PlainRSS",
    versionName = "1.0.0",
    versionCode = 1L,
    androidRelease = "16",
    sdkInt = 36,
  )

  @Test
  fun formatAppVersion_showsNameAndCode() {
    assertEquals("1.1.2 (4)", formatAppVersion("1.1.2", 4L))
  }

  @Test
  fun formatDeviceSummary_listsOnlyAppVersionAndroidVersionAndApiLevel() {
    assertEquals("PlainRSS 1.0.0 (1)\nAndroid 16 (API 36)", summary)
  }

  @Test
  fun aboutLinks_openTheAppPagesInOrder() {
    assertEquals(
      listOf(
        "https://plaintxtoffice.com/apps/plain-rss/",
        "https://plaintxtoffice.com/apps/plain-rss/privacy/",
        "https://plaintxtoffice.com/apps/plain-rss/terms/",
        "https://github.com/PlainTxtOffice/plain-rss/blob/main/docs/USER_MANUAL.md",
        null,
      ),
      AboutLink.entries.map { it.url },
    )
    assertEquals(AboutLink.SEND_FEEDBACK, AboutLink.entries.last())
  }

  @Test
  fun webForm_isTheFeedbackPageNotTheContactPage() {
    assertEquals("https://plaintxtoffice.com/feedback/", FEEDBACK_WEB_FORM_URL)
  }

  @Test
  fun feedbackEmailBody_leavesRoomToWriteAndEndsWithDeviceSummary() {
    val body = feedbackEmailBody(summary)

    assertTrue(body.startsWith("\n\n"))
    assertTrue(body.endsWith(summary))
    assertEquals(summary, body.trim())
  }

  @Test
  fun feedbackAddress_isSupportMailbox() {
    assertEquals("feedback@plaintxtoffice.com", FEEDBACK_ADDRESS)
  }
}
