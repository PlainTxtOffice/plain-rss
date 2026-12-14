package com.plaintxtoffice.plainrss

import com.plaintxtoffice.plainrss.data.InMemoryPreferencesRepository
import com.plaintxtoffice.plainrss.model.AppearanceMode
import com.plaintxtoffice.plainrss.model.FeedFetchResult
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
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

/** Covers the Appearance setting: its default, how it is saved and read, and which colors it picks. */
@OptIn(ExperimentalCoroutinesApi::class)
class AppearanceTest {
  @Before
  fun setUp() {
    Dispatchers.setMain(UnconfinedTestDispatcher())
  }

  @After
  fun tearDown() {
    Dispatchers.resetMain()
  }

  @Test
  fun default_isSystem() {
    assertEquals(AppearanceMode.SYSTEM, ReaderPreferences().appearance)
  }

  @Test
  fun fromStoredValue_readsSavedNamesAndFallsBackToSystem() {
    assertEquals(AppearanceMode.DARK, AppearanceMode.fromStoredValue("DARK"))
    assertEquals(AppearanceMode.LIGHT, AppearanceMode.fromStoredValue("LIGHT"))
    assertEquals(AppearanceMode.SYSTEM, AppearanceMode.fromStoredValue(null))
    assertEquals(AppearanceMode.SYSTEM, AppearanceMode.fromStoredValue("unknown"))
  }

  @Test
  fun useDarkTheme_followsTheDeviceOnlyForSystem() {
    assertTrue(AppearanceMode.SYSTEM.useDarkTheme(systemInDarkTheme = true))
    assertFalse(AppearanceMode.SYSTEM.useDarkTheme(systemInDarkTheme = false))
    assertFalse(AppearanceMode.LIGHT.useDarkTheme(systemInDarkTheme = true))
    assertTrue(AppearanceMode.DARK.useDarkTheme(systemInDarkTheme = false))
  }

  @Test
  fun setAppearance_isSavedAndReadBackByANewViewModel() = runTest {
    val preferences = InMemoryPreferencesRepository()
    viewModel(preferences).setAppearance(AppearanceMode.DARK)

    assertEquals(AppearanceMode.DARK, preferences.load().appearance)
    assertEquals(AppearanceMode.DARK, viewModel(preferences).uiState.value.preferences.appearance)
  }

  private fun viewModel(preferences: InMemoryPreferencesRepository) = ReaderViewModel(
    primaryStore = InMemoryLibraryStore(),
    preferencesRepository = preferences,
    feedFetcher = NoFeedFetcher(),
  )

  private class NoFeedFetcher : FeedFetcher {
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
