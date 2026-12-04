package com.plaintxtoffice.plainrss

import com.plaintxtoffice.plainrss.data.InMemoryPreferencesRepository
import com.plaintxtoffice.plainrss.model.Feed
import com.plaintxtoffice.plainrss.model.FeedFetchResult
import com.plaintxtoffice.plainrss.model.FetchedFeed
import com.plaintxtoffice.plainrss.model.ParsedArticle
import com.plaintxtoffice.plainrss.model.ParsedFeed
import com.plaintxtoffice.plainrss.network.FeedFetcher
import com.plaintxtoffice.plainrss.storage.InMemoryLibraryStore
import com.plaintxtoffice.plainrss.storage.LibrarySnapshot
import com.plaintxtoffice.plainrss.storage.LibraryStore
import com.plaintxtoffice.plainrss.viewmodel.ReaderViewModel
import java.io.IOException
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class ReaderViewModelRefreshTest {
  private val testDispatcher = UnconfinedTestDispatcher()

  @Before
  fun setUp() {
    Dispatchers.setMain(testDispatcher)
  }

  @After
  fun tearDown() {
    Dispatchers.resetMain()
  }

  private fun feed(title: String, guid: String = "g1") = FetchedFeed(
    parsed = ParsedFeed(
      title = title,
      articles = listOf(ParsedArticle(title = "Post", guid = guid)),
    ),
  )

  /** Answers from [feeds] while [online]; fails every request otherwise. Records each address asked for. */
  private class SwitchableFetcher : FeedFetcher {
    val feeds = mutableMapOf<String, FetchedFeed>()
    val requested = mutableListOf<String>()
    var online = true

    override suspend fun fetch(url: String, etag: String?, lastModified: String?): FeedFetchResult {
      requested += url
      if (!online) throw IOException("offline")
      return FeedFetchResult.Fetched(feeds[url] ?: throw IOException("Not found: $url"))
    }

    override suspend fun fetchNew(url: String): Pair<String, FetchedFeed> {
      requested += url
      if (!online) throw IOException("offline")
      return url to (feeds[url] ?: throw IOException("Not found: $url"))
    }
  }

  @Test
  fun automaticRefresh_staysQuietAndRetriesAfterAFailure() = runTest {
    val url = "https://example.com/feed.xml"
    val fetcher = SwitchableFetcher().apply {
      feeds[url] = feed("Example")
      online = false
    }
    var now = 100L * 60L * 60L * 1000L
    val viewModel = ReaderViewModel(
      primaryStore = InMemoryLibraryStore(
        LibrarySnapshot(feeds = listOf(Feed(url = url, title = "Example"))),
      ),
      preferencesRepository = InMemoryPreferencesRepository(),
      feedFetcher = fetcher,
      clock = { now },
    )
    advanceUntilIdle()

    // Opening offline: one attempt, no error dialog, and the attempt is not counted.
    assertEquals(1, fetcher.requested.size)
    assertNull(viewModel.uiState.value.errorMessage)
    assertEquals(0L, viewModel.uiState.value.preferences.lastAutoRefreshMillis)

    // Coming back a minute later, online: it tries again and now records the time.
    fetcher.online = true
    now += 60_000L
    viewModel.onAppForegrounded()
    advanceUntilIdle()
    assertEquals(2, fetcher.requested.size)
    assertEquals(now, viewModel.uiState.value.preferences.lastAutoRefreshMillis)
    assertEquals(1, viewModel.uiState.value.articles.size)

    // Within fifteen minutes of a refresh that loaded, it does not refresh again.
    now += 60_000L
    viewModel.onAppForegrounded()
    advanceUntilIdle()
    assertEquals(2, fetcher.requested.size)
  }

  @Test
  fun manualRefresh_showsItsFailures() = runTest {
    val url = "https://example.com/feed.xml"
    val fetcher = SwitchableFetcher().apply { feeds[url] = feed("Example") }
    val viewModel = ReaderViewModel(
      primaryStore = InMemoryLibraryStore(
        LibrarySnapshot(feeds = listOf(Feed(url = url, title = "Example"))),
      ),
      preferencesRepository = InMemoryPreferencesRepository(),
      feedFetcher = fetcher,
    )
    advanceUntilIdle()
    fetcher.online = false

    viewModel.refreshAllFeeds()
    advanceUntilIdle()

    assertEquals("Example: offline", viewModel.uiState.value.errorMessage)
  }

  @Test
  fun addFeed_storesAnHttpAddressAsHttps() = runTest {
    val fetcher = SwitchableFetcher().apply {
      feeds["https://example.com/feed.xml"] =
        feed("Example")
    }
    val viewModel = ReaderViewModel(
      primaryStore = InMemoryLibraryStore(),
      preferencesRepository = InMemoryPreferencesRepository(),
      feedFetcher = fetcher,
    )
    advanceUntilIdle()

    assertNull(viewModel.addFeed("http://Example.com/feed.xml"))
    assertEquals(
      listOf("https://example.com/feed.xml"),
      viewModel.uiState.value.feeds.map {
        it.url
      },
    )
    assertEquals("That feed is already added.", viewModel.addFeed("example.com/feed.xml"))
  }

  @Test
  fun importedName_survivesTheFirstRefresh() = runTest {
    val renamed = "https://example.com/renamed.xml"
    val same = "https://example.com/same.xml"
    val untitled = "https://example.com/untitled.xml"
    val fetcher = SwitchableFetcher().apply {
      feeds[renamed] = feed("Publisher One")
      feeds[same] = feed("Publisher Two")
      feeds[untitled] = feed("Publisher Three")
    }
    val viewModel = ReaderViewModel(
      primaryStore = InMemoryLibraryStore(),
      preferencesRepository = InMemoryPreferencesRepository(),
      feedFetcher = fetcher,
    )
    advanceUntilIdle()

    val opml =
      """
      <opml version="2.0"><body>
        <outline text="My Name For It" xmlUrl="http://example.com/renamed.xml"/>
        <outline text="Publisher Two" xmlUrl="$same"/>
        <outline xmlUrl="$untitled"/>
      </body></opml>
      """.trimIndent()
    viewModel.importOpml(opml.toByteArray())
    advanceUntilIdle()

    val feeds = viewModel.uiState.value.feeds.associateBy { it.url }
    assertEquals(setOf(renamed, same, untitled), feeds.keys)
    assertEquals("My Name For It", feeds.getValue(renamed).title)
    assertTrue(feeds.getValue(renamed).hasCustomTitle)
    // The same name as the publisher's is not a choice, so later publisher renames still apply.
    assertFalse(feeds.getValue(same).hasCustomTitle)
    // An entry without a title is listed under its address until the feed loads.
    assertEquals("Publisher Three", feeds.getValue(untitled).title)
    assertFalse(feeds.getValue(untitled).hasCustomTitle)
  }

  @Test
  fun changeMadeBeforeTheLibraryLoads_doesNotOverwriteIt() = runTest {
    val saved =
      LibrarySnapshot(feeds = listOf(Feed(url = "https://example.com/feed.xml", title = "Example")))
    val loadGate = CompletableDeferred<Unit>()
    val saves = mutableListOf<LibrarySnapshot>()
    val store = object : LibraryStore {
      override suspend fun load(): LibrarySnapshot {
        loadGate.await()
        return saved
      }

      override suspend fun save(snapshot: LibrarySnapshot) {
        saves += snapshot
      }
    }
    val viewModel = ReaderViewModel(
      primaryStore = store,
      preferencesRepository = InMemoryPreferencesRepository(
        com.plaintxtoffice.plainrss.model.ReaderPreferences(refreshOnOpen = false),
      ),
      feedFetcher = SwitchableFetcher(),
    )

    // The library is still loading; the screen already accepts input.
    assertNull(viewModel.saveFolder("Early"))
    advanceUntilIdle()
    assertTrue(saves.isEmpty())

    loadGate.complete(Unit)
    advanceUntilIdle()
    assertNotNull(viewModel.uiState.value.feeds.singleOrNull())
    assertTrue(saves.none { it.feeds.isEmpty() })
  }
}
