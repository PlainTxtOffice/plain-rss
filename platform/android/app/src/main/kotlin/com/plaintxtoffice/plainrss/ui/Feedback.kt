package com.plaintxtoffice.plainrss.ui

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.content.pm.PackageInfoCompat
import androidx.core.net.toUri
import com.plaintxtoffice.plainrss.R

/** Address that receives bug reports and feature requests. */
const val FEEDBACK_ADDRESS = "feedback@plaintxtoffice.com"

/** Web form for bug reports and feature requests, for people without an email app. */
const val FEEDBACK_WEB_FORM_URL = "https://plaintxtoffice.com/feedback/"

/** The app's page on plaintxtoffice.com. */
const val WEBSITE_URL = "https://plaintxtoffice.com/apps/plain-rss/"

/** The app's privacy policy page, the address the Play listing gives. */
const val PRIVACY_URL = "https://plaintxtoffice.com/apps/plain-rss/privacy/"

/** The app's Terms of Service page. */
const val TERMS_URL = "https://plaintxtoffice.com/apps/plain-rss/terms/"

/** The user manual on GitHub. */
const val USER_MANUAL_URL =
  "https://github.com/PlainTxtOffice/plain-rss/blob/main/docs/USER_MANUAL.md"

/** Kind of feedback a drafted email is about. */
enum class FeedbackKind {
  BUG_REPORT,
  FEATURE_REQUEST,
}

/**
 * Opens the user's email app with a drafted message of the given [kind] to [FEEDBACK_ADDRESS].
 *
 * The draft carries only the subject and the device summary. Feed addresses, article content and
 * the library are never added. Nothing is sent unless the user sends it. Returns false when no
 * email app can take the draft.
 */
fun openFeedbackEmail(context: Context, kind: FeedbackKind): Boolean {
  val kindLabel = context.getString(
    when (kind) {
      FeedbackKind.BUG_REPORT -> R.string.feedback_kind_bug
      FeedbackKind.FEATURE_REQUEST -> R.string.feedback_kind_feature
    },
  )
  val intent = Intent(Intent.ACTION_SENDTO, "mailto:".toUri())
    .putExtra(Intent.EXTRA_EMAIL, arrayOf(FEEDBACK_ADDRESS))
    .putExtra(Intent.EXTRA_SUBJECT, context.getString(R.string.feedback_subject, kindLabel))
    .putExtra(Intent.EXTRA_TEXT, feedbackEmailBody(deviceSummary(context)))
  return start(context, intent)
}

/** Opens [FEEDBACK_WEB_FORM_URL] in the browser. Returns false when no browser is available. */
fun openFeedbackWebForm(context: Context): Boolean = openInBrowser(context, FEEDBACK_WEB_FORM_URL)

/** Opens [PRIVACY_URL] in the browser. Returns false when no browser is available. */
fun openPrivacyPolicy(context: Context): Boolean = openInBrowser(context, PRIVACY_URL)

/** Opens [url] in the browser. Returns false when no browser is available. */
fun openInBrowser(context: Context, url: String): Boolean =
  start(context, Intent(Intent.ACTION_VIEW, url.toUri()).addCategory(Intent.CATEGORY_BROWSABLE))

private fun packageInfo(context: Context): PackageInfo =
  if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
    context.packageManager.getPackageInfo(
      context.packageName,
      PackageManager.PackageInfoFlags.of(0),
    )
  } else {
    context.packageManager.getPackageInfo(context.packageName, 0)
  }

/** The app's version as shown on the About screen, such as "1.1.2 (4)". */
fun appVersionText(context: Context): String {
  val info = packageInfo(context)
  return formatAppVersion(info.versionName.orEmpty(), PackageInfoCompat.getLongVersionCode(info))
}

/** Pure formatter behind [appVersionText]. */
fun formatAppVersion(versionName: String, versionCode: Long): String = "$versionName ($versionCode)"

/**
 * App and system facts that help reproduce a report: the app version, Android version and API
 * level only. Never includes feeds, articles, settings or the device model.
 */
fun deviceSummary(context: Context): String {
  val info = packageInfo(context)
  return formatDeviceSummary(
    appName = context.getString(R.string.app_name),
    versionName = info.versionName.orEmpty(),
    versionCode = PackageInfoCompat.getLongVersionCode(info),
    androidRelease = Build.VERSION.RELEASE.orEmpty(),
    sdkInt = Build.VERSION.SDK_INT,
  )
}

/** Formats the summary as two lines: app version name and code, then Android release and API level. */
fun formatDeviceSummary(
  appName: String,
  versionName: String,
  versionCode: Long,
  androidRelease: String,
  sdkInt: Int,
): String = buildString {
  append(appName).append(' ').append(versionName).append(" (").append(versionCode).append(")\n")
  append("Android ").append(androidRelease).append(" (API ").append(sdkInt).append(')')
}

/** Draft body: blank lines for the user's message, ending with [deviceSummary]. */
fun feedbackEmailBody(deviceSummary: String): String = "\n\n" + deviceSummary

private fun start(context: Context, intent: Intent): Boolean = try {
  context.startActivity(intent)
  true
} catch (_: ActivityNotFoundException) {
  false
}
