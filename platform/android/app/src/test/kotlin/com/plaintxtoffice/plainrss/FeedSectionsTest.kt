package com.plaintxtoffice.plainrss

import com.plaintxtoffice.plainrss.data.InMemoryPreferencesRepository
import com.plaintxtoffice.plainrss.domain.FeedSection
import com.plaintxtoffice.plainrss.domain.FeedSections
import com.plaintxtoffice.plainrss.domain.PodcastFeeds
import com.plaintxtoffice.plainrss.domain.ReaderLibrary
import com.plaintxtoffice.plainrss.domain.RssFeedParser
import com.plaintxtoffice.plainrss.domain.YouTubeAddress
import com.plaintxtoffice.plainrss.model.Feed
import com.plaintxtoffice.plainrss.model.FeedFetchResult
import com.plaintxtoffice.plainrss.model.FeedFilter
import com.plaintxtoffice.plainrss.model.FeedFolder
import com.plaintxtoffice.plainrss.model.FetchedFeed
import com.plaintxtoffice.plainrss.model.ParsedArticle
import com.plaintxtoffice.plainrss.model.ParsedFeed
import com.plaintxtoffice.plainrss.model.ReaderPreferences
import com.plaintxtoffice.plainrss.network.FeedFetcher
import com.plaintxtoffice.plainrss.storage.InMemoryLibraryStore
import com.plaintxtoffice.plainrss.storage.LibraryJsonCodec
import com.plaintxtoffice.plainrss.storage.LibrarySnapshot
import com.plaintxtoffice.plainrss.viewmodel.ReaderViewModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

/** Covers the built-in Podcasts and YouTube groups: which feeds belong and how they behave. */
@OptIn(ExperimentalCoroutinesApi::class)
class FeedSectionsTest {
  private val youTubeUrl =
    "https://www.youtube.com/feeds/videos.xml?channel_id=UC1234567890123456789012"
  private val podcast = Feed(url = "https://example.com/show.xml", title = "Show", isPodcast = true)
  private val youTube = Feed(url = youTubeUrl, title = "Channel", isPodcast = false)
  private val blog = Feed(url = "https://example.com/blog.xml", title = "Blog", isPodcast = false)

  @Before
  fun setUp() {
    Dispatchers.setMain(UnconfinedTestDispatcher())
  }

  @After
  fun tearDown() {
    Dispatchers.resetMain()
  }

  @Test
  fun feedsInNoFolder_goToTheirBuiltInGroup() {
    assertEquals(FeedSection.Podcasts, FeedSections.sectionOf(podcast, emptyList()))
    assertEquals(FeedSection.YouTube, FeedSections.sectionOf(youTube, emptyList()))
    assertEquals(FeedSection.Unfiled, FeedSections.sectionOf(blog, emptyList()))
    // Not yet checked for episodes, and a folder that no longer exists.
    assertEquals(
      FeedSection.Unfiled,
      FeedSections.sectionOf(blog.copy(isPodcast = null, folderId = "gone"), emptyList()),
    )
  }

  @Test
  fun aFeedInAFolder_staysThere() {
    val folders = listOf(FeedFolder(id = "f1", name = "Listening"))
    assertEquals(
      FeedSection.Folder("f1"),
      FeedSections.sectionOf(podcast.copy(folderId = "f1"), folders),
    )
    assertEquals("Listening", FeedSections.exportName(podcast.copy(folderId = "f1"), folders))
  }

  @Test
  fun aFolderNamedLikeAGroup_takesTheGroupsPlace() {
    val folders = listOf(FeedFolder(id = "p", name = "podcasts"))
    assertEquals(FeedSection.Folder("p"), FeedSections.sectionOf(podcast, folders))
    assertEquals(FeedSection.YouTube, FeedSections.sectionOf(youTube, folders))
    assertEquals(FeedSection.Unfiled, FeedSections.sectionOf(blog, folders))
    // Renaming that folder without changing its name is still allowed.
    assertEquals(
      "Podcasts",
      ReaderLibrary.validateFolderName("Podcasts", folders, excludingId = "p"),
    )
  }

  @Test
  fun export_namesTheBuiltInGroups() {
    assertEquals("Podcasts", FeedSections.exportName(podcast, emptyList()))
    assertEquals("YouTube", FeedSections.exportName(youTube, emptyList()))
    assertNull(FeedSections.exportName(blog, emptyList()))
  }

  @Test
  fun youTubeFeedAddress_isRecognised() {
    assertTrue(YouTubeAddress.isFeed(youTubeUrl))
    assertTrue(YouTubeAddress.isFeed("https://www.youtube.com/feeds/videos.xml?playlist_id=PL1"))
    assertFalse(YouTubeAddress.isFeed("https://www.youtube.com/@name"))
    assertFalse(YouTubeAddress.isFeed("https://example.com/feeds/videos.xml"))
  }

  @Test
  fun episodes_areAudioOrVideoAttachments() {
    assertTrue(PodcastFeeds.isEpisode("https://cdn.example.com/e", "audio/mpeg"))
    assertTrue(PodcastFeeds.isEpisode("https://cdn.example.com/e", "Video/MP4"))
    assertTrue(PodcastFeeds.isEpisode("https://cdn.example.com/e.MP3?x=1", null))
    assertTrue(PodcastFeeds.isEpisode("https://cdn.example.com/e.m4a", "application/octet-stream"))
    assertFalse(PodcastFeeds.isEpisode("https://cdn.example.com/cover.jpg", "image/jpeg"))
    assertFalse(PodcastFeeds.isEpisode("https://cdn.example.com/e.mp3", "application/pdf"))
    assertFalse(PodcastFeeds.isEpisode("https://cdn.example.com/paper", null))

    assertTrue(PodcastFeeds.isPodcast(episodeCount = 1, entryCount = 2))
    assertFalse(PodcastFeeds.isPodcast(episodeCount = 1, entryCount = 3))
    assertFalse(PodcastFeeds.isPodcast(episodeCount = 0, entryCount = 0))
  }

  @Test
  fun parser_marksAFeedOfEpisodesAsAPodcast() {
    fun rss(items: String) =
      "<rss version=\"2.0\"><channel><title>T</title>$items</channel></rss>".toByteArray()
    val episode =
      "<item><title>E</title>" +
        "<enclosure url=\"https://cdn.example.com/e.mp3\" type=\"audio/mpeg\"/></item>"
    val post = "<item><title>P</title><link>https://example.com/p</link></item>"

    assertTrue(RssFeedParser.parse(rss(episode + episode + post)).isPodcast)
    assertFalse(RssFeedParser.parse(rss(episode + post + post)).isPodcast)
    assertFalse(RssFeedParser.parse(rss(post)).isPodcast)
    assertFalse(RssFeedParser.parse(rss("")).isPodcast)
  }

  @Test
  fun store_keepsWhetherAFeedIsAPodcast() {
    val snapshot =
      LibrarySnapshot(feeds = listOf(podcast, blog, blog.copy(url = "u", isPodcast = null)))
    assertEquals(snapshot, LibraryJsonCodec.decode(LibraryJsonCodec.encode(snapshot)))
    // A library saved before the app recorded it loads as not yet checked.
    val old = """{"feeds":[{"url":"https://example.com/a.xml","title":"A"}]}"""
    assertNull(LibraryJsonCodec.decode(old).feeds.single().isPodcast)
  }

  /** Serves one feed and records the validators each refresh sent. */
  private class RecordingFetcher(private val feed: FetchedFeed) : FeedFetcher {
    val etags = mutableListOf<String?>()

    override suspend fun fetch(url: String, etag: String?, lastModified: String?): FeedFetchResult {
      etags += etag
      return FeedFetchResult.Fetched(feed)
    }

    override suspend fun fetchNew(url: String): Pair<String, FetchedFeed> = url to feed
  }

  private fun fetched(isPodcast: Boolean) = FetchedFeed(
    parsed = ParsedFeed(
      title = "Show",
      articles = listOf(ParsedArticle(title = "Episode", guid = "g1")),
      isPodcast = isPodcast,
    ),
    etag = "v2",
  )

  @Test
  fun addingAPodcast_listsItUnderPodcastsAndOpensThatGroup() = runTest {
    val preferences = InMemoryPreferencesRepository()
    val viewModel = ReaderViewModel(
      primaryStore = InMemoryLibraryStore(),
      preferencesRepository = preferences,
      feedFetcher = RecordingFetcher(fetched(isPodcast = true)),
    )
    viewModel.toggleFolderCollapsed(ReaderPreferences.PODCASTS_FOLDER_ID)

    assertNull(viewModel.addFeed("https://example.com/show.xml"))

    val state = viewModel.uiState.value
    assertEquals(listOf("Show"), state.feedsIn(FeedSection.Podcasts).map { it.title })
    assertTrue(state.unfiledFeeds.isEmpty())
    assertTrue(state.preferences.collapsedFolders.isEmpty())

    viewModel.selectFilter(FeedFilter.Podcasts)
    assertEquals(listOf("Episode"), viewModel.uiState.value.visibleArticles.map { it.title })
    viewModel.selectFilter(FeedFilter.Unfiled)
    assertTrue(viewModel.uiState.value.visibleArticles.isEmpty())

    assertTrue(viewModel.exportOpml(nowMillis = 0L).contains("text=\"Podcasts\""))
  }

  @Test
  fun aFeedSavedByAnOlderVersion_isDownloadedInFullOnceToBeChecked() = runTest {
    val fetcher = RecordingFetcher(fetched(isPodcast = true))
    val saved = Feed(url = "https://example.com/show.xml", title = "Show", etag = "v1")
    val viewModel = ReaderViewModel(
      primaryStore = InMemoryLibraryStore(LibrarySnapshot(feeds = listOf(saved))),
      preferencesRepository = InMemoryPreferencesRepository(
        ReaderPreferences(refreshOnOpen = false),
      ),
      feedFetcher = fetcher,
    )
    assertEquals(FeedSection.Unfiled, viewModel.uiState.value.sectionOf(saved))

    viewModel.refreshAllFeeds()
    viewModel.refreshAllFeeds()

    // The first refresh sends no validator, so the server cannot answer "not modified".
    assertEquals(listOf(null, "v2"), fetcher.etags)
    val feed = viewModel.uiState.value.feeds.single()
    assertEquals(FeedSection.Podcasts, viewModel.uiState.value.sectionOf(feed))
  }

  @Test
  fun collapsingPodcastsOverTheSelectedFeed_selectsTheGroup() = runTest {
    val viewModel = ReaderViewModel(
      primaryStore = InMemoryLibraryStore(LibrarySnapshot(feeds = listOf(podcast))),
      preferencesRepository = InMemoryPreferencesRepository(
        ReaderPreferences(refreshOnOpen = false),
      ),
      feedFetcher = RecordingFetcher(fetched(isPodcast = true)),
    )
    viewModel.selectFilter(FeedFilter.FeedItem(podcast.url))

    viewModel.toggleFolderCollapsed(ReaderPreferences.UNFILED_FOLDER_ID)
    assertEquals(FeedFilter.FeedItem(podcast.url), viewModel.uiState.value.selectedFilter)

    viewModel.toggleFolderCollapsed(ReaderPreferences.PODCASTS_FOLDER_ID)
    assertEquals(FeedFilter.Podcasts, viewModel.uiState.value.selectedFilter)
  }
}
