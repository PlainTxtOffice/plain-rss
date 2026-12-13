package com.plaintxtoffice.plainrss.domain

import com.plaintxtoffice.plainrss.model.Feed
import com.plaintxtoffice.plainrss.model.FeedFilter
import com.plaintxtoffice.plainrss.model.FeedFolder
import com.plaintxtoffice.plainrss.model.ReaderPreferences

/** The group a feed is listed under in the feed list. */
sealed interface FeedSection {
  /** Feeds in no folder that are neither podcasts nor YouTube feeds. */
  data object Unfiled : FeedSection

  /** Podcasts in no folder. */
  data object Podcasts : FeedSection

  /** YouTube channels and playlists in no folder. */
  data object YouTube : FeedSection

  /** A folder the user created. */
  data class Folder(val id: String) : FeedSection

  /** The key that remembers whether the group is collapsed. */
  val collapseId: String
    get() = when (this) {
      Unfiled -> ReaderPreferences.UNFILED_FOLDER_ID
      Podcasts -> ReaderPreferences.PODCASTS_FOLDER_ID
      YouTube -> ReaderPreferences.YOUTUBE_FOLDER_ID
      is Folder -> id
    }

  /** The filter that shows the group's articles. */
  val filter: FeedFilter
    get() = when (this) {
      Unfiled -> FeedFilter.Unfiled
      Podcasts -> FeedFilter.Podcasts
      YouTube -> FeedFilter.YouTube
      is Folder -> FeedFilter.Folder(id)
    }
}

/**
 * Sorts feeds into the feed list's groups. A feed the user put in a folder stays there. A feed
 * in no folder goes to Podcasts or YouTube when it is one, and to Unfiled otherwise.
 */
object FeedSections {
  const val UNFILED_NAME = "Unfiled"
  const val PODCASTS_NAME = "Podcasts"
  const val YOUTUBE_NAME = "YouTube"

  /** Names a new folder cannot take, because a built-in group has them. */
  val RESERVED_NAMES = listOf(UNFILED_NAME, PODCASTS_NAME, YOUTUBE_NAME)

  /** The built-in group for a feed in no folder. */
  fun builtIn(feed: Feed): FeedSection = when {
    YouTubeAddress.isFeed(feed.url) -> FeedSection.YouTube
    feed.isPodcast == true -> FeedSection.Podcasts
    else -> FeedSection.Unfiled
  }

  /**
   * The group [feed] is listed under. A folder the user named Podcasts or YouTube before the
   * app had those groups takes the group's place, so the name never appears twice.
   */
  fun sectionOf(feed: Feed, folders: List<FeedFolder>): FeedSection {
    if (folders.any { it.id == feed.folderId }) return FeedSection.Folder(feed.folderId.orEmpty())
    val section = builtIn(feed)
    val name = builtInName(section) ?: return section
    val namesake = folders.firstOrNull { it.name.equals(name, ignoreCase = true) }
    return if (namesake != null) FeedSection.Folder(namesake.id) else section
  }

  /** The name OPML export gives a feed's group, or null for a feed that is unfiled. */
  fun exportName(feed: Feed, folders: List<FeedFolder>): String? =
    when (val section = sectionOf(feed, folders)) {
      is FeedSection.Folder -> folders.firstOrNull { it.id == section.id }?.name
      else -> builtInName(section)
    }

  private fun builtInName(section: FeedSection): String? = when (section) {
    FeedSection.Podcasts -> PODCASTS_NAME
    FeedSection.YouTube -> YOUTUBE_NAME
    else -> null
  }
}
