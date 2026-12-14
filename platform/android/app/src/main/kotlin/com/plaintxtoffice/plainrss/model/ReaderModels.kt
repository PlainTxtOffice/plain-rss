package com.plaintxtoffice.plainrss.model

/**
 * Represents a subscribed RSS or Atom feed stored in the local library.
 */
data class Feed(
  val url: String,
  val title: String,
  val lastFetchedAt: Long? = null,
  val etag: String? = null,
  val lastModified: String? = null,
  val folderId: String? = null,
  val retentionEnabled: Boolean = true,
  /** True once the user renames the feed, so a refresh keeps their title. */
  val hasCustomTitle: Boolean = false,
  /**
   * Whether the feed is a podcast, judged from its last download. Null until a download has
   * been checked, as for feeds saved by a version that did not record it.
   */
  val isPodcast: Boolean? = null,
)

/**
 * Represents a downloaded article belonging to a [Feed].
 */
data class Article(
  val guid: String,
  val feedUrl: String,
  val title: String,
  val link: String? = null,
  val summary: String = "",
  val contentHtml: String? = null,
  val publishedAt: Long? = null,
  val isRead: Boolean = false,
  val isStarred: Boolean = false,
  val fetchedAt: Long = System.currentTimeMillis(),
) {
  /** Composite key uniquely identifying an article across all feeds. */
  val id: String
    get() = "$feedUrl\u0000$guid"
}

/**
 * Represents a user-created folder for organizing feeds.
 */
data class FeedFolder(val id: String, val name: String)

/**
 * Filter applied to the article list.
 */
sealed interface FeedFilter {
  data object All : FeedFilter
  data object Unread : FeedFilter
  data object Starred : FeedFilter
  data object Unfiled : FeedFilter
  data object Podcasts : FeedFilter
  data object YouTube : FeedFilter
  data class Folder(val id: String) : FeedFilter
  data class FeedItem(val url: String) : FeedFilter
}

/**
 * Sort order for the article list.
 *
 * Preferences persist the enum [name]. [legacyLabel] is the English label that older versions
 * persisted instead; it is kept only so those stored values still load. Localized display labels
 * live in the UI layer.
 */
enum class ArticleOrder(private val legacyLabel: String) {
  NEWEST("Newest first"),
  OLDEST("Oldest first"),
  TITLE("Title"),
  UNREAD("Unread first"),
  ;

  companion object {
    /** Returns the entry for a persisted [value] (enum name or legacy label), or the default. */
    fun fromStoredValue(value: String?): ArticleOrder =
      entries.firstOrNull { it.name == value || it.legacyLabel == value } ?: NEWEST
  }
}

/**
 * Sort order for the subscription feed list.
 *
 * Preferences persist the enum [name]. [legacyLabel] is the English label that older versions
 * persisted instead; it is kept only so those stored values still load. Localized display labels
 * live in the UI layer.
 */
enum class FeedOrder(private val legacyLabel: String) {
  TITLE("Title"),
  UNREAD("Unread count"),
  UPDATED("Recently refreshed"),
  ;

  companion object {
    /** Returns the entry for a persisted [value] (enum name or legacy label), or the default. */
    fun fromStoredValue(value: String?): FeedOrder =
      entries.firstOrNull { it.name == value || it.legacyLabel == value } ?: TITLE
  }
}

/**
 * Display format for article publication dates.
 *
 * Preferences persist the enum [name]. [legacyLabel] is the English label that older versions
 * persisted instead; it is kept only so those stored values still load. Localized display labels
 * live in the UI layer.
 */
enum class DateDisplay(private val legacyLabel: String) {
  AUTOMATIC("Relative, then date"),
  RELATIVE("Relative"),
  DATE("Date"),
  DATE_TIME("Date and time"),
  ;

  companion object {
    /** Returns the entry for a persisted [value] (enum name or legacy label), or the default. */
    fun fromStoredValue(value: String?): DateDisplay =
      entries.firstOrNull { it.name == value || it.legacyLabel == value } ?: AUTOMATIC
  }
}

/**
 * How long a feed may go without a new article before the feed list warns that it has gone quiet.
 * Preferences persist the enum [name].
 */
enum class QuietFeedWarning(val days: Int) {
  OFF(0),
  ONE_MONTH(30),
  THREE_MONTHS(90),
  SIX_MONTHS(180),
  ONE_YEAR(365),
  ;

  companion object {
    /** Returns the entry for a persisted [value], or the default of three months. */
    fun fromStoredValue(value: String?): QuietFeedWarning =
      entries.firstOrNull { it.name == value } ?: THREE_MONTHS
  }
}

/**
 * The app's color scheme: [SYSTEM] follows the device, [LIGHT] and [DARK] fix it.
 */
enum class AppearanceMode {
  SYSTEM,
  LIGHT,
  DARK,
  ;

  /** Whether to draw dark colors, given whether the device itself is in dark mode. */
  fun useDarkTheme(systemInDarkTheme: Boolean): Boolean = when (this) {
    SYSTEM -> systemInDarkTheme
    LIGHT -> false
    DARK -> true
  }

  companion object {
    /** Returns the entry for a persisted [value], or [SYSTEM]. */
    fun fromStoredValue(value: String?): AppearanceMode =
      entries.firstOrNull { it.name == value } ?: SYSTEM
  }
}

/**
 * User-configurable reader preferences.
 */
data class ReaderPreferences(
  val articleRetention: Int = DEFAULT_RETENTION,
  val refreshOnOpen: Boolean = true,
  val articleOrder: ArticleOrder = ArticleOrder.NEWEST,
  val feedOrder: FeedOrder = FeedOrder.TITLE,
  val dateDisplay: DateDisplay = DateDisplay.AUTOMATIC,
  val lastAutoRefreshMillis: Long = 0L,
  /**
   * Folder ids whose feeds are hidden in the feed list. [UNFILED_FOLDER_ID],
   * [PODCASTS_FOLDER_ID] and [YOUTUBE_FOLDER_ID] stand for the built-in groups.
   */
  val collapsedFolders: Set<String> = emptySet(),
  val quietFeedWarning: QuietFeedWarning = QuietFeedWarning.THREE_MONTHS,
  /** Whether the feed list shows folders and built-in groups that hold no feed. */
  val showEmptyFolders: Boolean = true,
  /** Light, dark, or following the device. */
  val appearance: AppearanceMode = AppearanceMode.SYSTEM,
) {
  companion object {
    const val UNFILED_FOLDER_ID = "unfiled"
    const val PODCASTS_FOLDER_ID = "podcasts"
    const val YOUTUBE_FOLDER_ID = "youtube"
    const val DEFAULT_RETENTION = 200
    val RETENTION_OPTIONS = listOf(50, 100, 200, 500, 1000)
  }
}

/**
 * Parsed feed metadata and articles produced by [com.plaintxtoffice.plainrss.domain.RssFeedParser].
 */
data class ParsedFeed(
  val title: String,
  val articles: List<ParsedArticle>,
  /** True when most entries carry an audio or video attachment, as podcast episodes do. */
  val isPodcast: Boolean = false,
)

/**
 * Single parsed article entry from an RSS or Atom document.
 */
data class ParsedArticle(
  val title: String = "Untitled Article",
  val link: String? = null,
  val summary: String = "",
  val contentHtml: String? = null,
  val publishedAt: Long? = null,
  val guid: String? = null,
)

/**
 * Downloaded and parsed feed along with HTTP conditional-request validators.
 */
data class FetchedFeed(
  val parsed: ParsedFeed,
  val etag: String? = null,
  val lastModified: String? = null,
)

/**
 * Result of fetching a known feed URL.
 */
sealed interface FeedFetchResult {
  data object NotModified : FeedFetchResult
  data class Fetched(val feed: FetchedFeed) : FeedFetchResult
}

/**
 * Subscription entry read from or written to an OPML document.
 */
data class OpmlFeed(val title: String, val url: String, val folder: String? = null)

/**
 * Domain error thrown when a feed document cannot be parsed.
 */
class RssParserException(
  override val message: String = "The feed could not be parsed.",
  cause: Throwable? = null,
) : Exception(message, cause)

/**
 * Domain error thrown when downloading or discovering a feed fails.
 */
sealed class FeedException(override val message: String) : Exception(message) {
  class InvalidResponse : FeedException("Invalid response from server.")
  class ServerError(statusCode: Int) :
    FeedException("The feed server returned an error (HTTP $statusCode).")
  class TooLarge : FeedException("That feed is too large to download.")
  class NoFeedFound : FeedException("No RSS or Atom feed was found at that address.")
  class InsecureConnection :
    FeedException(
      "Android blocks insecure http:// connections. Use the https:// version of the feed URL.",
    )
}

/**
 * Domain error thrown when an OPML file is invalid.
 */
class OpmlException(
  override val message: String = "That file isn't a valid OPML subscription list.",
  cause: Throwable? = null,
) : Exception(message, cause)
