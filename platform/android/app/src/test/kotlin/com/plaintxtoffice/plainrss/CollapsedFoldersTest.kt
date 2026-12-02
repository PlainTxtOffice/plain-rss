package com.plaintxtoffice.plainrss

import com.plaintxtoffice.plainrss.data.InMemoryPreferencesRepository
import com.plaintxtoffice.plainrss.model.FeedFetchResult
import com.plaintxtoffice.plainrss.model.FeedFilter
import com.plaintxtoffice.plainrss.model.FetchedFeed
import com.plaintxtoffice.plainrss.model.ParsedFeed
import com.plaintxtoffice.plainrss.model.ReaderPreferences
import com.plaintxtoffice.plainrss.network.FeedFetcher
import com.plaintxtoffice.plainrss.storage.InMemoryLibraryStore
import com.plaintxtoffice.plainrss.viewmodel.ReaderViewModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Before
import org.junit.Test

/** Covers folding folders in the feed list: what is remembered and where the selection goes. */
@OptIn(ExperimentalCoroutinesApi::class)
class CollapsedFoldersTest {
  private val preferences = InMemoryPreferencesRepository()

  @Before
  fun setUp() {
    Dispatchers.setMain(UnconfinedTestDispatcher())
  }

  @After
  fun tearDown() {
    Dispatchers.resetMain()
  }

  private fun viewModel() =
    ReaderViewModel(
      primaryStore = InMemoryLibraryStore(),
      preferencesRepository = preferences,
      feedFetcher = TitleFeedFetcher(),
    )

  @Test
  fun toggling_isSavedAndUndoneByASecondToggle() = runTest {
    val viewModel = viewModel()

    viewModel.toggleFolderCollapsed("folder-1")
    viewModel.toggleFolderCollapsed(ReaderPreferences.UNFILED_FOLDER_ID)
    assertEquals(setOf("folder-1", "unfiled"), viewModel.uiState.value.preferences.collapsedFolders)
    assertEquals(setOf("folder-1", "unfiled"), preferences.load().collapsedFolders)

    viewModel.toggleFolderCollapsed("folder-1")
    assertEquals(setOf("unfiled"), preferences.load().collapsedFolders)
  }

  @Test
  fun collapsingOverTheSelectedFeed_selectsItsFolder() = runTest {
    val viewModel = viewModel()
    assertNull(viewModel.addFeed("https://a.example/feed"))
    assertNull(viewModel.addFeed("https://b.example/feed"))
    assertNull(viewModel.saveFolder("News"))
    val folderId = viewModel.uiState.value.folders.single().id
    viewModel.moveFeedToFolder("https://a.example/feed", folderId)

    viewModel.selectFilter(FeedFilter.FeedItem("https://a.example/feed"))
    viewModel.toggleFolderCollapsed(ReaderPreferences.UNFILED_FOLDER_ID)
    // The selected feed is in News, so folding Unfiled leaves the selection alone.
    assertEquals(
      FeedFilter.FeedItem("https://a.example/feed"),
      viewModel.uiState.value.selectedFilter,
    )

    viewModel.toggleFolderCollapsed(folderId)
    assertEquals(FeedFilter.Folder(folderId), viewModel.uiState.value.selectedFilter)

    viewModel.toggleFolderCollapsed(ReaderPreferences.UNFILED_FOLDER_ID)
    viewModel.selectFilter(FeedFilter.FeedItem("https://b.example/feed"))
    viewModel.toggleFolderCollapsed(ReaderPreferences.UNFILED_FOLDER_ID)
    assertEquals(FeedFilter.Unfiled, viewModel.uiState.value.selectedFilter)
  }

  @Test
  fun addingAFeed_opensUnfiled_andRemovingAFolderForgetsIt() = runTest {
    val viewModel = viewModel()
    assertNull(viewModel.saveFolder("News"))
    val folderId = viewModel.uiState.value.folders.single().id
    viewModel.toggleFolderCollapsed(folderId)
    viewModel.toggleFolderCollapsed(ReaderPreferences.UNFILED_FOLDER_ID)

    assertNull(viewModel.addFeed("https://a.example/feed"))
    assertEquals(setOf(folderId), preferences.load().collapsedFolders)

    viewModel.removeFolder(folderId)
    assertEquals(emptySet<String>(), preferences.load().collapsedFolders)
  }

  private class TitleFeedFetcher : FeedFetcher {
    private fun feed(url: String) =
      FetchedFeed(parsed = ParsedFeed(title = url, articles = emptyList()))

    override suspend fun fetch(
      url: String,
      etag: String?,
      lastModified: String?,
    ): FeedFetchResult = FeedFetchResult.Fetched(feed(url))

    override suspend fun fetchNew(url: String): Pair<String, FetchedFeed> = url to feed(url)
  }
}
