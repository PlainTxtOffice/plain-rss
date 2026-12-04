package com.plaintxtoffice.plainrss

import com.plaintxtoffice.plainrss.data.InMemoryPreferencesRepository
import com.plaintxtoffice.plainrss.domain.FeedActivity
import com.plaintxtoffice.plainrss.domain.FeedQuietness
import com.plaintxtoffice.plainrss.model.Article
import com.plaintxtoffice.plainrss.model.Feed
import com.plaintxtoffice.plainrss.model.FeedFetchResult
import com.plaintxtoffice.plainrss.model.FetchedFeed
import com.plaintxtoffice.plainrss.model.QuietFeedWarning
import com.plaintxtoffice.plainrss.network.FeedFetcher
import com.plaintxtoffice.plainrss.storage.InMemoryLibraryStore
import com.plaintxtoffice.plainrss.viewmodel.ReaderViewModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Before
import org.junit.Test

/** Covers the warning for feeds that have stopped publishing, and its setting. */
@OptIn(ExperimentalCoroutinesApi::class)
class FeedActivityTest {
  private val day = 24L * 60 * 60 * 1000
  private val now = 1_800_000_000_000L

  @Before
  fun setUp() {
    Dispatchers.setMain(UnconfinedTestDispatcher())
  }

  @After
  fun tearDown() {
    Dispatchers.resetMain()
  }

  private fun article(feedUrl: String, guid: String, publishedAt: Long?, fetchedAt: Long = now) =
    Article(
      guid = guid,
      feedUrl = feedUrl,
      title = guid,
      publishedAt = publishedAt,
      fetchedAt = fetchedAt,
    )

  @Test
  fun newestArticle_usesPublicationTimeOrFirstSeenTime() {
    val articles = listOf(
      article("f", "a", publishedAt = now - 40 * day),
      article("f", "b", publishedAt = null, fetchedAt = now - 10 * day),
    )
    assertEquals(now - 10 * day, FeedActivity.newestArticleMillis(articles))
    assertNull(FeedActivity.newestArticleMillis(emptyList()))
  }

  @Test
  fun quietness_warnsOnlyPastTheLimit() {
    assertNull(
      FeedActivity.quietness(now - 89 * day, lastFetchedAt = now, nowMillis = now, days = 90),
    )
    assertEquals(
      FeedQuietness.Since(now - 91 * day),
      FeedActivity.quietness(now - 91 * day, lastFetchedAt = now, nowMillis = now, days = 90),
    )
  }

  @Test
  fun quietness_warnsAboutALoadedFeedWithNoArticles() {
    assertEquals(
      FeedQuietness.NoArticles,
      FeedActivity.quietness(null, lastFetchedAt = now, nowMillis = now, days = 30),
    )
  }

  @Test
  fun quietness_staysSilentWhenOffOrNeverLoaded() {
    assertNull(
      FeedActivity.quietness(now - 400 * day, lastFetchedAt = now, nowMillis = now, days = 0),
    )
    // A feed that never loaded already shows a refresh error.
    assertNull(FeedActivity.quietness(null, lastFetchedAt = null, nowMillis = now, days = 30))
  }

  @Test
  fun quietFeeds_listsOnlyTheQuietOnes() {
    val feeds = listOf(
      Feed(url = "busy", title = "Busy", lastFetchedAt = now),
      Feed(url = "quiet", title = "Quiet", lastFetchedAt = now),
      Feed(url = "empty", title = "Empty", lastFetchedAt = now),
      Feed(url = "new", title = "New"),
    )
    val articles = listOf(
      article("busy", "1", publishedAt = now - 2 * day),
      article("quiet", "2", publishedAt = now - 200 * day),
    )

    assertEquals(
      mapOf(
        "quiet" to FeedQuietness.Since(now - 200 * day),
        "empty" to FeedQuietness.NoArticles,
      ),
      FeedActivity.quietFeeds(feeds, articles, now, days = 90),
    )
    assertEquals(
      emptyMap<String, FeedQuietness>(),
      FeedActivity.quietFeeds(feeds, articles, now, days = 0),
    )
  }

  @Test
  fun warningSetting_defaultsToThreeMonthsAndReadsStoredNames() {
    assertEquals(QuietFeedWarning.THREE_MONTHS, QuietFeedWarning.fromStoredValue(null))
    assertEquals(QuietFeedWarning.THREE_MONTHS, QuietFeedWarning.fromStoredValue("unknown"))
    assertEquals(QuietFeedWarning.OFF, QuietFeedWarning.fromStoredValue("OFF"))
    assertEquals(365, QuietFeedWarning.fromStoredValue("ONE_YEAR").days)
  }

  @Test
  fun setQuietFeedWarning_isSaved() {
    val preferences = InMemoryPreferencesRepository()
    val viewModel = ReaderViewModel(
      primaryStore = InMemoryLibraryStore(),
      preferencesRepository = preferences,
      feedFetcher = UnusedFeedFetcher(),
    )

    viewModel.setQuietFeedWarning(QuietFeedWarning.SIX_MONTHS)

    assertEquals(QuietFeedWarning.SIX_MONTHS, viewModel.uiState.value.preferences.quietFeedWarning)
    assertEquals(QuietFeedWarning.SIX_MONTHS, preferences.load().quietFeedWarning)
  }

  /** Never called: changing a setting fetches nothing. */
  private class UnusedFeedFetcher : FeedFetcher {
    override suspend fun fetch(url: String, etag: String?, lastModified: String?): FeedFetchResult =
      error("Not expected to fetch $url")

    override suspend fun fetchNew(url: String): Pair<String, FetchedFeed> =
      error("Not expected to fetch $url")
  }
}
