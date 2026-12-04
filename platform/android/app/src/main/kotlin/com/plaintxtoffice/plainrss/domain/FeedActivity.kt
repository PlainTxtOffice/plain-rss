package com.plaintxtoffice.plainrss.domain

import com.plaintxtoffice.plainrss.model.Article
import com.plaintxtoffice.plainrss.model.Feed

/** Why the feed list warns that a feed has stopped publishing. */
sealed interface FeedQuietness {
  /** The feed loaded but lists no articles. */
  data object NoArticles : FeedQuietness

  /** The newest article appeared at [newestArticleMillis], longer ago than the warning allows. */
  data class Since(val newestArticleMillis: Long) : FeedQuietness
}

/** Works out whether a feed has stopped publishing, from the articles the app has kept. */
object FeedActivity {
  private const val MILLIS_PER_DAY = 24L * 60 * 60 * 1000

  /**
   * When the newest of [articles] appeared: its publication time, or for an undated article the
   * time the app first saw it. Null when there are no articles.
   */
  fun newestArticleMillis(articles: List<Article>): Long? =
    articles.maxOfOrNull { it.publishedAt ?: it.fetchedAt }

  /**
   * Whether to warn about a feed whose newest article appeared at [newestArticleMillis]. A feed
   * that has never loaded ([lastFetchedAt] null) gets no warning, because the refresh error
   * already covers it; [days] of zero turns the warning off.
   */
  fun quietness(
    newestArticleMillis: Long?,
    lastFetchedAt: Long?,
    nowMillis: Long,
    days: Int,
  ): FeedQuietness? {
    if (days <= 0 || lastFetchedAt == null) return null
    if (newestArticleMillis == null) return FeedQuietness.NoArticles
    val limit = days * MILLIS_PER_DAY
    return if (nowMillis - newestArticleMillis >
      limit
    ) {
      FeedQuietness.Since(newestArticleMillis)
    } else {
      null
    }
  }

  /** The warning for each quiet feed in [feeds], keyed by feed URL. Feeds without one are left out. */
  fun quietFeeds(
    feeds: List<Feed>,
    articles: List<Article>,
    nowMillis: Long,
    days: Int,
  ): Map<String, FeedQuietness> {
    if (days <= 0) return emptyMap()
    val articlesByFeed = articles.groupBy { it.feedUrl }
    return feeds
      .mapNotNull { feed ->
        val newest = newestArticleMillis(articlesByFeed[feed.url].orEmpty())
        quietness(newest, feed.lastFetchedAt, nowMillis, days)?.let { feed.url to it }
      }
      .toMap()
  }
}
