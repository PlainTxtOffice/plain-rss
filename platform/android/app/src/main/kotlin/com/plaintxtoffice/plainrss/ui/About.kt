package com.plaintxtoffice.plainrss.ui

import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import com.plaintxtoffice.plainrss.R
import com.plaintxtoffice.plainrss.ui.theme.PlainRssTheme
import java.time.Year

/** One link row on the About screen. */
enum class AboutLink(val url: String?) {
  WEBSITE(WEBSITE_URL),
  PRIVACY_POLICY(PRIVACY_URL),
  TERMS_OF_SERVICE(TERMS_URL),
  USER_MANUAL(USER_MANUAL_URL),

  /** Opens the feedback screen rather than a page. */
  SEND_FEEDBACK(null),
}

/**
 * About screen: the app icon, name, and version, then Website, Privacy Policy, Terms of Service,
 * User Manual, and Send Feedback, ending with the copyright line.
 *
 * [onOpenUrl] returns false when no browser can open the page; the screen then says so.
 */
@Composable
fun AboutDialog(
  versionText: String,
  onOpenUrl: (String) -> Boolean,
  onOpenFeedback: () -> Unit,
  onDismiss: () -> Unit,
  copyrightYear: Int = Year.now().value,
) {
  var linkFailed by rememberSaveable { mutableStateOf(false) }

  AlertDialog(
    onDismissRequest = onDismiss,
    title = { Text(stringResource(R.string.action_about)) },
    text = {
      Column(
        modifier = Modifier
          .fillMaxWidth()
          .verticalScroll(rememberScrollState()),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(4.dp),
      ) {
        AppIcon()
        Text(
          text = stringResource(R.string.app_name),
          style = MaterialTheme.typography.titleLarge,
          fontWeight = FontWeight.SemiBold,
        )
        Text(
          text = stringResource(R.string.about_version, versionText),
          style = MaterialTheme.typography.bodyMedium,
          color = MaterialTheme.colorScheme.onSurfaceVariant,
          modifier = Modifier.testTag("appVersionText"),
        )
        HorizontalDivider()
        for (link in AboutLink.entries) {
          TextButton(
            onClick = {
              val url = link.url
              if (url == null) {
                onOpenFeedback()
              } else {
                linkFailed = !onOpenUrl(url)
              }
            },
            modifier = Modifier
              .fillMaxWidth()
              .testTag("aboutRow_${link.name}"),
          ) {
            Text(text = link.label(), modifier = Modifier.fillMaxWidth())
          }
        }
        if (linkFailed) {
          Text(
            text = stringResource(R.string.about_link_failed),
            color = MaterialTheme.colorScheme.error,
            style = MaterialTheme.typography.bodySmall,
            modifier = Modifier.testTag("aboutLinkError"),
          )
        }
        HorizontalDivider()
        Text(
          text = stringResource(R.string.about_copyright, copyrightYear),
          style = MaterialTheme.typography.bodySmall,
          color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
      }
    },
    confirmButton = {
      TextButton(onClick = onDismiss, modifier = Modifier.testTag("aboutDone")) {
        Text(stringResource(R.string.action_done))
      }
    },
  )
}

/** The launcher icon, drawn from its background and foreground layers with rounded corners. */
@Composable
private fun AppIcon(modifier: Modifier = Modifier) {
  Box(
    modifier = modifier
      .size(72.dp)
      .clip(RoundedCornerShape(16.dp)),
  ) {
    Image(
      painter = painterResource(R.drawable.ic_launcher_background),
      contentDescription = null,
      modifier = Modifier.size(72.dp),
    )
    // The adaptive icon's foreground keeps a safe zone; scale it up to fill the tile.
    Image(
      painter = painterResource(R.drawable.ic_launcher_foreground),
      contentDescription = null,
      modifier = Modifier
        .size(72.dp)
        .scale(ADAPTIVE_FOREGROUND_SCALE),
    )
  }
}

private const val ADAPTIVE_FOREGROUND_SCALE = 1.5f

@Composable
private fun AboutLink.label(): String = stringResource(
  when (this) {
    AboutLink.WEBSITE -> R.string.about_website
    AboutLink.PRIVACY_POLICY -> R.string.action_privacy
    AboutLink.TERMS_OF_SERVICE -> R.string.about_terms
    AboutLink.USER_MANUAL -> R.string.about_user_manual
    AboutLink.SEND_FEEDBACK -> R.string.action_send_feedback
  },
)

@Preview(name = "About light")
@Preview(name = "About dark", uiMode = android.content.res.Configuration.UI_MODE_NIGHT_YES)
@Composable
private fun AboutDialogPreview() {
  PlainRssTheme {
    AboutDialog(
      versionText = "1.3.0 (9)",
      onOpenUrl = { true },
      onOpenFeedback = {},
      onDismiss = {},
      copyrightYear = 2026,
    )
  }
}
