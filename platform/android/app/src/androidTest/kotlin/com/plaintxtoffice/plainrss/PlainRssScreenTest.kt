package com.plaintxtoffice.plainrss

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assert
import androidx.compose.ui.test.assertContentDescriptionEquals
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import com.plaintxtoffice.plainrss.model.Article
import com.plaintxtoffice.plainrss.model.Feed
import com.plaintxtoffice.plainrss.model.QuietFeedWarning
import com.plaintxtoffice.plainrss.model.ReaderPreferences
import com.plaintxtoffice.plainrss.network.ReaderImageFetcher
import com.plaintxtoffice.plainrss.ui.AboutDialog
import com.plaintxtoffice.plainrss.ui.FeedbackDialog
import com.plaintxtoffice.plainrss.ui.FeedbackKind
import com.plaintxtoffice.plainrss.ui.PRIVACY_URL
import com.plaintxtoffice.plainrss.ui.PlainRssScreen
import com.plaintxtoffice.plainrss.ui.theme.PlainRssTheme
import com.plaintxtoffice.plainrss.viewmodel.ReaderUiState
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test

class PlainRssScreenTest {
  @get:Rule
  val composeTestRule = createComposeRule()

  private val fakeImageFetcher = object : ReaderImageFetcher {
    override suspend fun fetchPng(url: String): ByteArray = ByteArray(0)
  }

  @Test
  fun emptyLibrary_showsAddFirstFeedAndImportActions() {
    composeTestRule.setContent {
      PlainRssTheme {
        PlainRssScreen(
          uiState = ReaderUiState(isLoaded = true),
          imageFetcher = fakeImageFetcher,
          onSelectFilter = {},
          onSelectArticle = {},
          onSearchQueryChange = {},
          onToggleArticleRead = {},
          onToggleArticleStarred = {},
          onMarkVisibleAsRead = {},
          onAllowImages = {},
          onHideImages = {},
          onAddFeed = { null },
          onRefreshAll = {},
          onRenameFeed = { _, _ -> },
          onMoveFeedToFolder = { _, _ -> },
          onToggleFolderCollapsed = {},
          onRemoveFeed = {},
          onSaveFolder = { _, _ -> null },
          onRemoveFolder = {},
          onRetentionChange = {},
          onApplyRetentionToAll = {},
          onRefreshOnOpenChange = {},
          onArticleOrderChange = {},
          onFeedOrderChange = {},
          onDateDisplayChange = {},
          onShowEmptyFoldersChange = {},
          onQuietFeedWarningChange = {},
          onAppearanceChange = {},
          onRequestImportOpml = {},
          onRequestExportOpml = {},
          onOpenExternalUrl = {},
          onClearErrorMessage = {},
          onClearImportSummary = {},
          onRetryStorage = {},
          onContinueWithoutSaving = {},
        )
      }
    }

    composeTestRule.onNodeWithText("All Articles").assertIsDisplayed()
    composeTestRule.onNodeWithTag("addFirstFeedButton").assertIsDisplayed()
    composeTestRule.onNodeWithTag("importFromAnotherAppButton").assertIsDisplayed()
  }

  @Test
  fun foldingUnfiled_hidesItsFeedsUntilItIsOpenedAgain() {
    var currentState by mutableStateOf(
      ReaderUiState(
        isLoaded = true,
        feeds = listOf(Feed(url = "https://example.com/feed.xml", title = "Example Feed")),
      ),
    )

    composeTestRule.setContent {
      PlainRssTheme {
        PlainRssScreen(
          uiState = currentState,
          imageFetcher = fakeImageFetcher,
          onSelectFilter = {},
          onSelectArticle = {},
          onSearchQueryChange = {},
          onToggleArticleRead = {},
          onToggleArticleStarred = {},
          onMarkVisibleAsRead = {},
          onAllowImages = {},
          onHideImages = {},
          onAddFeed = { null },
          onRefreshAll = {},
          onRenameFeed = { _, _ -> },
          onMoveFeedToFolder = { _, _ -> },
          onToggleFolderCollapsed = { id ->
            val folded = currentState.preferences.collapsedFolders
            currentState = currentState.copy(
              preferences = currentState.preferences.copy(
                collapsedFolders = if (id in folded) folded - id else folded + id,
              ),
            )
          },
          onRemoveFeed = {},
          onSaveFolder = { _, _ -> null },
          onRemoveFolder = {},
          onRetentionChange = {},
          onApplyRetentionToAll = {},
          onRefreshOnOpenChange = {},
          onArticleOrderChange = {},
          onFeedOrderChange = {},
          onDateDisplayChange = {},
          onShowEmptyFoldersChange = {},
          onQuietFeedWarningChange = {},
          onAppearanceChange = {},
          onRequestImportOpml = {},
          onRequestExportOpml = {},
          onOpenExternalUrl = {},
          onClearErrorMessage = {},
          onClearImportSummary = {},
          onRetryStorage = {},
          onContinueWithoutSaving = {},
        )
      }
    }

    composeTestRule.onNodeWithText("Example Feed").assertIsDisplayed()
    composeTestRule.onNodeWithTag("toggle_filterUnfiled")
      .assertContentDescriptionEquals("Collapse Unfiled")
      .performClick()
    composeTestRule.onNodeWithText("Example Feed").assertDoesNotExist()
    assertEquals(
      setOf(ReaderPreferences.UNFILED_FOLDER_ID),
      currentState.preferences.collapsedFolders,
    )
    // Folding is not selecting: the feed list is still the screen on show.
    composeTestRule.onNodeWithTag("toggle_filterUnfiled")
      .assertContentDescriptionEquals("Expand Unfiled")
      .performClick()
    composeTestRule.onNodeWithText("Example Feed").assertIsDisplayed()
  }

  @Test
  fun podcastsAndYouTube_haveTheirOwnGroups() {
    var currentState by mutableStateOf(
      ReaderUiState(
        isLoaded = true,
        feeds = listOf(
          Feed(url = "https://example.com/feed.xml", title = "Example Feed"),
          Feed(url = "https://example.com/show.xml", title = "Example Show", isPodcast = true),
          Feed(
            url = "https://www.youtube.com/feeds/videos.xml?playlist_id=PL1",
            title = "Example Channel",
          ),
        ),
      ),
    )

    composeTestRule.setContent {
      PlainRssTheme {
        PlainRssScreen(
          uiState = currentState,
          imageFetcher = fakeImageFetcher,
          onSelectFilter = {},
          onSelectArticle = {},
          onSearchQueryChange = {},
          onToggleArticleRead = {},
          onToggleArticleStarred = {},
          onMarkVisibleAsRead = {},
          onAllowImages = {},
          onHideImages = {},
          onAddFeed = { null },
          onRefreshAll = {},
          onRenameFeed = { _, _ -> },
          onMoveFeedToFolder = { _, _ -> },
          onToggleFolderCollapsed = { id ->
            val folded = currentState.preferences.collapsedFolders
            currentState = currentState.copy(
              preferences = currentState.preferences.copy(
                collapsedFolders = if (id in folded) folded - id else folded + id,
              ),
            )
          },
          onRemoveFeed = {},
          onSaveFolder = { _, _ -> null },
          onRemoveFolder = {},
          onRetentionChange = {},
          onApplyRetentionToAll = {},
          onRefreshOnOpenChange = {},
          onArticleOrderChange = {},
          onFeedOrderChange = {},
          onDateDisplayChange = {},
          onShowEmptyFoldersChange = {},
          onQuietFeedWarningChange = {},
          onAppearanceChange = {},
          onRequestImportOpml = {},
          onRequestExportOpml = {},
          onOpenExternalUrl = {},
          onClearErrorMessage = {},
          onClearImportSummary = {},
          onRetryStorage = {},
          onContinueWithoutSaving = {},
        )
      }
    }

    composeTestRule.onNodeWithTag("filterPodcasts").assertIsDisplayed()
    composeTestRule.onNodeWithTag("filterYouTube").assertIsDisplayed()
    composeTestRule.onNodeWithText("Example Show").assertIsDisplayed()
    composeTestRule.onNodeWithText("Example Channel").assertIsDisplayed()

    // Folding Podcasts hides the show and leaves the other groups open.
    composeTestRule.onNodeWithTag("toggle_filterPodcasts")
      .assertContentDescriptionEquals("Collapse Podcasts")
      .performClick()
    composeTestRule.onNodeWithText("Example Show").assertDoesNotExist()
    composeTestRule.onNodeWithText("Example Feed").assertIsDisplayed()
    composeTestRule.onNodeWithText("Example Channel").assertIsDisplayed()
    assertEquals(
      setOf(ReaderPreferences.PODCASTS_FOLDER_ID),
      currentState.preferences.collapsedFolders,
    )

    // A library without such feeds still lists both groups, without a fold arrow.
    currentState = currentState.copy(feeds = currentState.feeds.take(1))
    composeTestRule.onNodeWithTag("filterPodcasts").assertIsDisplayed()
    composeTestRule.onNodeWithTag("filterYouTube").assertIsDisplayed()
    composeTestRule.onNodeWithTag("toggle_filterPodcasts").assertDoesNotExist()

    // With Show empty folders off, a group without feeds is hidden.
    currentState =
      currentState.copy(preferences = currentState.preferences.copy(showEmptyFolders = false))
    composeTestRule.onNodeWithTag("filterPodcasts").assertDoesNotExist()
    composeTestRule.onNodeWithTag("filterYouTube").assertDoesNotExist()
    composeTestRule.onNodeWithTag("filterUnfiled").assertIsDisplayed()
  }

  @Test
  fun selectingFeed_displaysArticlesAndOpensDetail() {
    val sampleFeed = Feed(
      url = "https://example.com/feed.xml",
      title = "Example Feed",
    )
    val sampleArticle = Article(
      guid = "item-1",
      feedUrl = sampleFeed.url,
      title = "Sample Article Headline",
      summary = "Short summary of the article.",
      publishedAt = 1_760_000_000_000L,
    )
    var currentState by mutableStateOf(
      ReaderUiState(
        isLoaded = true,
        feeds = listOf(sampleFeed),
        articles = listOf(sampleArticle),
      ),
    )

    composeTestRule.setContent {
      PlainRssTheme {
        PlainRssScreen(
          uiState = currentState,
          imageFetcher = fakeImageFetcher,
          onSelectFilter = { filter ->
            currentState = currentState.copy(selectedFilter = filter, selectedArticleId = null)
          },
          onSelectArticle = { articleId ->
            currentState = currentState.copy(selectedArticleId = articleId)
          },
          onSearchQueryChange = { query ->
            currentState = currentState.copy(searchQuery = query)
          },
          onToggleArticleRead = {},
          onToggleArticleStarred = {},
          onMarkVisibleAsRead = {},
          onAllowImages = {},
          onHideImages = {},
          onAddFeed = { null },
          onRefreshAll = {},
          onRenameFeed = { _, _ -> },
          onMoveFeedToFolder = { _, _ -> },
          onToggleFolderCollapsed = {},
          onRemoveFeed = {},
          onSaveFolder = { _, _ -> null },
          onRemoveFolder = {},
          onRetentionChange = {},
          onApplyRetentionToAll = {},
          onRefreshOnOpenChange = {},
          onArticleOrderChange = {},
          onFeedOrderChange = {},
          onDateDisplayChange = {},
          onShowEmptyFoldersChange = {},
          onQuietFeedWarningChange = {},
          onAppearanceChange = {},
          onRequestImportOpml = {},
          onRequestExportOpml = {},
          onOpenExternalUrl = {},
          onClearErrorMessage = {},
          onClearImportSummary = {},
          onRetryStorage = {},
          onContinueWithoutSaving = {},
        )
      }
    }

    composeTestRule.onNodeWithText("Example Feed").performClick()
    composeTestRule.onNodeWithText("Sample Article Headline").assertIsDisplayed()
    composeTestRule.onNodeWithText("Sample Article Headline").performClick()
    composeTestRule.onNodeWithText("Remote images are off").assertIsDisplayed()
  }

  @Test
  fun aboutDialog_showsVersionAndOpensEachLink() {
    val openedUrls = mutableListOf<String>()
    var browserAvailable = true
    var feedbackRequests = 0
    composeTestRule.setContent {
      PlainRssTheme {
        AboutDialog(
          versionText = "1.3.0 (9)",
          onOpenUrl = { url ->
            openedUrls += url
            browserAvailable
          },
          onOpenFeedback = { feedbackRequests++ },
          onDismiss = {},
          copyrightYear = 2026,
        )
      }
    }

    composeTestRule.onNodeWithText("PlainRSS").assertIsDisplayed()
    composeTestRule.onNodeWithText("Version 1.3.0 (9)").assertIsDisplayed()
    composeTestRule.onNodeWithText("© 2026 Plain Text Office LLC").assertIsDisplayed()
    for (row in listOf("WEBSITE", "PRIVACY_POLICY", "TERMS_OF_SERVICE", "USER_MANUAL")) {
      composeTestRule.onNodeWithTag("aboutRow_$row").performClick()
    }
    assertEquals(4, openedUrls.size)
    assertEquals("https://plaintxtoffice.com/apps/plain-rss/terms/", openedUrls[2])
    composeTestRule.onNodeWithTag("aboutLinkError").assertDoesNotExist()

    composeTestRule.onNodeWithTag("aboutRow_SEND_FEEDBACK").performClick()
    assertEquals(1, feedbackRequests)

    browserAvailable = false
    composeTestRule.onNodeWithTag("aboutRow_WEBSITE").performClick()
    composeTestRule.onNodeWithTag("aboutLinkError").assertIsDisplayed()
  }

  @Test
  fun feedbackDialog_draftsEmailByKindAndReportsMissingApps() {
    val emailKinds = mutableListOf<FeedbackKind>()
    var emailAvailable = true
    var privacyRequests = 0
    composeTestRule.setContent {
      PlainRssTheme {
        FeedbackDialog(
          onSendEmail = { kind ->
            emailKinds += kind
            emailAvailable
          },
          onOpenWebForm = { false },
          onOpenPrivacyPolicy = {
            privacyRequests++
            false
          },
          onDismiss = {},
        )
      }
    }

    composeTestRule.onNodeWithTag("feedbackReportBugButton").performClick()
    composeTestRule.onNodeWithTag("feedbackRequestFeatureButton").performClick()
    assertEquals(listOf(FeedbackKind.BUG_REPORT, FeedbackKind.FEATURE_REQUEST), emailKinds)
    composeTestRule.onNodeWithTag("feedbackError").assertDoesNotExist()

    emailAvailable = false
    composeTestRule.onNodeWithTag("feedbackReportBugButton").performClick()
    composeTestRule
      .onNodeWithText("No email app is available on this device. Use the Web Form instead.")
      .assertIsDisplayed()

    composeTestRule.onNodeWithTag("feedbackWebFormButton").performClick()
    composeTestRule.onNodeWithTag("feedbackError").assertIsDisplayed()

    composeTestRule.onNodeWithTag("feedbackPrivacyPolicyButton").performClick()
    assertEquals(1, privacyRequests)
    composeTestRule
      .onNodeWithText("No browser is available. The privacy policy is at $PRIVACY_URL.")
      .assertIsDisplayed()
    composeTestRule.onNodeWithTag("feedbackDone").assertIsDisplayed()
  }

  @Test
  fun feedList_warnsAboutQuietFeedsAndArticlesShowTheUnreadDot() {
    val now = System.currentTimeMillis()
    val day = 24L * 60 * 60 * 1000
    val quietFeed =
      Feed(url = "https://quiet.example/feed", title = "Quiet Feed", lastFetchedAt = now)
    val emptyFeed =
      Feed(url = "https://empty.example/feed", title = "Empty Feed", lastFetchedAt = now)
    val unread =
      Article(
        guid = "unread",
        feedUrl = quietFeed.url,
        title = "Unread Story",
        publishedAt =
          now - 200 * day,
      )
    val read = Article(
      guid = "read",
      feedUrl = quietFeed.url,
      title = "Read Story",
      publishedAt = now - 201 * day,
      isRead = true,
    )
    var currentState by mutableStateOf(
      ReaderUiState(
        isLoaded = true,
        feeds = listOf(quietFeed, emptyFeed),
        articles = listOf(unread, read),
      ),
    )

    composeTestRule.setContent {
      PlainRssTheme {
        PlainRssScreen(
          uiState = currentState,
          imageFetcher = fakeImageFetcher,
          onSelectFilter = { filter -> currentState = currentState.copy(selectedFilter = filter) },
          onSelectArticle = {},
          onSearchQueryChange = {},
          onToggleArticleRead = {},
          onToggleArticleStarred = {},
          onMarkVisibleAsRead = {},
          onAllowImages = {},
          onHideImages = {},
          onAddFeed = { null },
          onRefreshAll = {},
          onRenameFeed = { _, _ -> },
          onMoveFeedToFolder = { _, _ -> },
          onToggleFolderCollapsed = {},
          onRemoveFeed = {},
          onSaveFolder = { _, _ -> null },
          onRemoveFolder = {},
          onRetentionChange = {},
          onApplyRetentionToAll = {},
          onRefreshOnOpenChange = {},
          onArticleOrderChange = {},
          onFeedOrderChange = {},
          onDateDisplayChange = {},
          onShowEmptyFoldersChange = {},
          onAppearanceChange = {},
          onQuietFeedWarningChange = { warning ->
            currentState =
              currentState.copy(
                preferences = currentState.preferences.copy(quietFeedWarning = warning),
              )
          },
          onRequestImportOpml = {},
          onRequestExportOpml = {},
          onOpenExternalUrl = {},
          onClearErrorMessage = {},
          onClearImportSummary = {},
          onRetryStorage = {},
          onContinueWithoutSaving = {},
        )
      }
    }

    composeTestRule.onNodeWithText("No articles").assertIsDisplayed()
    composeTestRule.onNodeWithText("No new articles since", substring = true).assertIsDisplayed()

    currentState = currentState.copy(
      preferences = currentState.preferences.copy(quietFeedWarning = QuietFeedWarning.OFF),
    )
    composeTestRule.onNodeWithTag("quietFeedWarning").assertDoesNotExist()

    composeTestRule.onNodeWithText("Quiet Feed").performClick()
    composeTestRule.onNodeWithTag("unreadDot_unread", useUnmergedTree = true).assertExists()
    composeTestRule.onNodeWithTag("readDot_read", useUnmergedTree = true).assertExists()
    composeTestRule.onNodeWithText("Unread Story")
      .assert(SemanticsMatcher.expectValue(SemanticsProperties.StateDescription, "Unread"))
  }
}
