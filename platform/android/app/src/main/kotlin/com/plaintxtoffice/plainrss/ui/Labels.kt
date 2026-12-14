package com.plaintxtoffice.plainrss.ui

import androidx.compose.runtime.Composable
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.ui.res.stringResource
import com.plaintxtoffice.plainrss.R
import com.plaintxtoffice.plainrss.domain.FeedSection
import com.plaintxtoffice.plainrss.domain.FeedSections
import com.plaintxtoffice.plainrss.model.AppearanceMode
import com.plaintxtoffice.plainrss.model.ArticleOrder
import com.plaintxtoffice.plainrss.model.DateDisplay
import com.plaintxtoffice.plainrss.model.Feed
import com.plaintxtoffice.plainrss.model.FeedFilter
import com.plaintxtoffice.plainrss.model.FeedFolder
import com.plaintxtoffice.plainrss.model.FeedOrder
import com.plaintxtoffice.plainrss.model.QuietFeedWarning

/** Localized Settings label for an article sort order. */
@Composable
@ReadOnlyComposable
fun ArticleOrder.displayLabel(): String = stringResource(
  when (this) {
    ArticleOrder.NEWEST -> R.string.article_order_newest
    ArticleOrder.OLDEST -> R.string.article_order_oldest
    ArticleOrder.TITLE -> R.string.article_order_title
    ArticleOrder.UNREAD -> R.string.article_order_unread
  },
)

/** Localized Settings label for a feed sort order. */
@Composable
@ReadOnlyComposable
fun FeedOrder.displayLabel(): String = stringResource(
  when (this) {
    FeedOrder.TITLE -> R.string.feed_order_title
    FeedOrder.UNREAD -> R.string.feed_order_unread
    FeedOrder.UPDATED -> R.string.feed_order_updated
  },
)

/** Localized Settings label for an article date format. */
@Composable
@ReadOnlyComposable
fun DateDisplay.displayLabel(): String = stringResource(
  when (this) {
    DateDisplay.AUTOMATIC -> R.string.date_display_automatic
    DateDisplay.RELATIVE -> R.string.date_display_relative
    DateDisplay.DATE -> R.string.date_display_date
    DateDisplay.DATE_TIME -> R.string.date_display_date_time
  },
)

/** Localized Settings label for an appearance choice. */
@Composable
@ReadOnlyComposable
fun AppearanceMode.displayLabel(): String = stringResource(
  when (this) {
    AppearanceMode.SYSTEM -> R.string.appearance_system
    AppearanceMode.LIGHT -> R.string.appearance_light
    AppearanceMode.DARK -> R.string.appearance_dark
  },
)

/** Localized Settings label for how long a feed may go quiet before the feed list warns. */
@Composable
@ReadOnlyComposable
fun QuietFeedWarning.displayLabel(): String = stringResource(
  when (this) {
    QuietFeedWarning.OFF -> R.string.quiet_feed_off
    QuietFeedWarning.ONE_MONTH -> R.string.quiet_feed_one_month
    QuietFeedWarning.THREE_MONTHS -> R.string.quiet_feed_three_months
    QuietFeedWarning.SIX_MONTHS -> R.string.quiet_feed_six_months
    QuietFeedWarning.ONE_YEAR -> R.string.quiet_feed_one_year
  },
)

/**
 * Localized title of the articles pane for [selectedFilter]: the filter's name, the selected
 * folder's name, or the selected feed's title.
 */
@Composable
@ReadOnlyComposable
internal fun articlesPaneTitle(
  selectedFilter: FeedFilter?,
  folders: List<FeedFolder>,
  feeds: List<Feed>,
): String = when (selectedFilter) {
  null, FeedFilter.All -> stringResource(R.string.filter_all_articles)

  FeedFilter.Unread -> stringResource(R.string.filter_unread)

  FeedFilter.Starred -> stringResource(R.string.filter_starred)

  FeedFilter.Unfiled -> stringResource(R.string.filter_unfiled)

  FeedFilter.Podcasts -> stringResource(R.string.filter_podcasts)

  FeedFilter.YouTube -> stringResource(R.string.filter_youtube)

  is FeedFilter.Folder ->
    folders.firstOrNull { it.id == selectedFilter.id }?.name
      ?: stringResource(R.string.nav_title_folder_fallback)

  is FeedFilter.FeedItem ->
    feeds.firstOrNull { it.url == selectedFilter.url }?.title
      ?: stringResource(R.string.nav_title_articles_fallback)
}

/**
 * The Move to folder entry that takes [feed] out of every folder, named for the group it would
 * join. Null when one of the user's folders stands in for that group, since the folder is
 * already in the list.
 */
@Composable
@ReadOnlyComposable
internal fun noFolderLabel(feed: Feed, folders: List<FeedFolder>): String? =
  when (FeedSections.sectionOf(feed.copy(folderId = null), folders)) {
    FeedSection.Unfiled -> stringResource(R.string.filter_unfiled)
    FeedSection.Podcasts -> stringResource(R.string.filter_podcasts)
    FeedSection.YouTube -> stringResource(R.string.filter_youtube)
    is FeedSection.Folder -> null
  }
