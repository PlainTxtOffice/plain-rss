---
last_updated: 2026-12-14
version: 6.8.2
product_versions:
  windows: "1.2.0"
  ios: "1.3.0"
  android: "1.3.0"
generated_from: "dev-docs/specs/USER_MANUAL_SPEC.instructions.md"
---

# User Manual

## Overview

PlainRSS is an RSS and Atom reader for people who want to follow websites from
one place. The Windows app uses a desktop window with subscriptions, articles,
and previews. iOS and Android use a feed list, article
list, and article reader.

This manual describes the current repository implementation. Windows metadata
reports version **1.2.0**; iOS application metadata reports **1.3.0**, build
**11**; Android application metadata reports **1.3.0**, build **9**. Version
1.2.0 is available on Google Play and the App Store. Features marked with an iOS
or Android version need that version or later. Windows 1.2.0 is available from
the Microsoft Store and as an installer from the project's GitHub releases.
Features differ between platforms.

<!-- Verified from: platform/windows/pyproject.toml; platform/ios/plain RSS.xcodeproj/project.pbxproj; platform/android/app/build.gradle.kts; platform/windows/plain_rss/gui/views/root_window/window.py; platform/ios/plain RSS/ContentView.swift; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt -->

## Installation and Setup

### Check installation availability

| Platform | Requirements and availability |
| --- | --- |
| Windows | Version 1.2.0, for 64-bit Windows. Get it from the [Microsoft Store](https://apps.microsoft.com/detail/9NFLC9PST2Q9), which keeps it up to date, or download the installer from the [1.2.0 release on GitHub](https://github.com/PlainTxtOffice/plain-rss/releases/tag/v1.2.0). |
| iOS | Version 1.2.0 on the [App Store](https://apps.apple.com/app/id6837553488). Requires iOS 26.4 or later on iPhone or iPad. |
| Android | Version 1.2.0 on [Google Play](https://play.google.com/store/apps/details?id=com.plaintxtoffice.plainrss). Requires Android 8.0 or later. |

Install the Android app from Google Play or the iOS app from the App Store;
neither needs an account or further setup. Once an installed copy is
available, follow the tasks below.

On Windows, get PlainRSS from the Microsoft Store, which installs it and keeps
it up to date, or download `plain-rss-setup.exe` from GitHub. The installer
installs PlainRSS for every user of the PC and adds a Start menu shortcut.
Windows asks for administrator approval. A newer installer replaces the older
version and keeps your library. The installer is signed by Plain Text Office
LLC, and the release lists its SHA-256 checksum in `SHA256SUMS.txt`.

<!-- Verified from: platform/windows/pyproject.toml; platform/windows/scripts/advanced_installer/build-installer.ps1; platform/windows/scripts/advanced_installer/README.md; platform/windows/plain_rss/config/path_handler.py [resolve_storage]; platform/windows/scripts/nuitka/README.md; platform/ios/plain RSS.xcodeproj/project.pbxproj; platform/android/app/build.gradle.kts [applicationId, minSdk]; gh release list [v1.0.0] -->

### Add your first subscription

Have an RSS or Atom feed address ready. Prefer an HTTPS feed URL. Windows
accepts a feed, website, YouTube channel, or playlist address and adds
`https://` to a bare address. Windows 1.0.0 stores an `http://` address as
`https://` and loads feeds and images over HTTPS only. iOS and Android add
`https://` when you omit the scheme, but insecure HTTP connections may be
blocked. iOS 1.1.1 and Android 1.1.1 store an `http://` address as `https://`
and loads feeds and images over HTTPS only. On iOS and Android you can enter a
website's address instead: when the page is not a feed, the app subscribes to
the RSS or Atom feed that the page advertises. No account sign-in is part of the
implemented feed-adding workflow.

<!-- Verified from: platform/windows/plain_rss/gui/views/root_window/window.py [_add_feed]; platform/ios/plain RSS/ContentView.swift [addFeed, friendlyMessage]; platform/ios/plain RSS/FeedFetcher.swift [fetchNew]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [addFeed]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/network/FeedFetcher.kt [fetchNew]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/RssFeedParser.kt [FeedDiscovery] -->

## Starting the Program

### Start on Windows

Open **PlainRSS** from the Start menu after installing. The window opens your
saved library. By default it checks feeds on opening or returning, with 15
minutes between automatic checks. Choose **File > Quit** or close the window to
exit. If a refresh is active, the app finishes stopping it before closing.

<!-- Verified from: platform/windows/plain_rss/main.py; platform/windows/plain_rss/gui/app.py; platform/windows/plain_rss/gui/views/root_window/window.py [closeEvent] -->

### Start on iOS

Open the installed **PlainRSS** app. On a compact display, start from the feed
list; on a wider display, the app can show multiple columns. Automatic refresh
is enabled by default and checks feeds on opening or returning to the app,
with at least 15 minutes between automatic attempts. On iOS 1.1.1, an automatic
refresh that fails shows no error and is tried again the next time you open or
return to the app; refresh manually to see the errors. Return to the Home Screen
when finished; there is no in-app Quit command.

<!-- Verified from: platform/ios/plain RSS/PlainRSSApp.swift; platform/ios/plain RSS/ContentView.swift [refreshIfStale]; platform/ios/plain RSS/ReaderSettings.swift -->

### Start on Android

Open the installed **PlainRSS** app. On a narrow display, start from the feed
list; on a wider display, the app shows the feed list, article list, and reader
side by side. Automatic refresh is enabled by default and checks feeds on
opening or returning to the app, with at least 15 minutes between automatic
attempts. On Android 1.1.1, an automatic refresh that fails shows no error and
is tried again the next time you open or return to the app; refresh manually to
see the errors. The app follows the device's light or dark theme. Leave the app
with the device's Home navigation; there is no in-app Quit command.

<!-- Verified from: platform/android/app/src/main/res/values/strings.xml [app_name]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/MainActivity.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt [PlainRssScreen]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [refreshIfStale, onAppForegrounded]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/theme/Theme.kt [PlainRssTheme] -->

## Getting Around

| Platform | Main areas and controls |
| --- | --- |
| Windows | Choose a collection, folder, or subscription in the sidebar. Search or sort articles in the middle pane and read the selection on the right. Open **Folders** to organize feeds. |
| iOS | **All Articles**, **Unread**, **Starred**, **Unfiled**, **Podcasts**, **YouTube**, folders, and individual feeds. Use **Add Feed**, **Refresh**, **Folders**, and **More** from the feed list. On iOS 1.3.0, **More** contains **Import OPML…**, **Settings**, and **Export OPML…**, and **Send Feedback** is in the bottom toolbar; earlier versions also list the privacy policy and **Send Feedback** under **More**. |
| Android | **All Articles**, **Unread**, **Starred**, **Unfiled**, **Podcasts**, **YouTube**, folders, and individual feeds. Use **Folders**, **Refresh**, **Add Feed**, and **More** at the top of the feed list. **More** contains **Import OPML…**, **Settings**, **Privacy Policy**, **Send Feedback**, and **Export OPML…**. On Android 1.3.0, **Send Feedback** is also at the end of the feed list. Each feed has an options button for moving, renaming, and removing it. |

On Windows, drag the pane dividers to adjust the reading space. On iOS and
Android, select a feed or filter, then an article; use the navigation controls
to return.

<!-- Verified from: platform/windows/plain_rss/gui/views/root_window/layout.py; platform/windows/plain_rss/gui/views/root_window/window.py; platform/ios/plain RSS/ContentView.swift; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt [FeedsPane, FeedRowItem, ArticlesPane]; platform/android/app/src/main/res/values/strings.xml -->

## Everyday Tasks

### Subscribe to a feed

#### Add a Windows subscription

1. Choose **Add feed** in the sidebar.
1. Enter a feed URL, a website address, or a YouTube channel or playlist
   address.
1. Accept the dialog. A successful download opens the subscription. If a website
   advertises an RSS or Atom feed, Windows follows that link. Duplicate
   subscriptions are rejected.

<!-- Verified from: platform/windows/plain_rss/gui/views/root_window/window.py [_add_feed]; platform/windows/plain_rss/gui/events/subscription_refresh.py [_merge]; platform/windows/plain_rss/domains/feeds/addresses.py; platform/windows/plain_rss/domains/feeds/rss.py [FeedFetcher] -->

#### Add a podcast or YouTube channel on Windows

PlainRSS files podcasts under **Podcasts** and YouTube channels and playlists
under **YouTube** by itself, so you add them like any other feed.

1. Copy the address:
   - For a podcast, copy its RSS feed address from the podcast's website or
     directory listing (often labelled **RSS**).
   - For YouTube, copy the channel's address, such as
     `youtube.com/@name` or `youtube.com/channel/…`, or a playlist's
     `youtube.com/playlist?list=…` address.
1. Choose **Add feed** in the sidebar.
1. Paste the address and accept the dialog.

The new subscription opens. A podcast appears under **Podcasts** once
PlainRSS sees audio episodes in it, and a channel or playlist appears under
**YouTube**. If a podcast lands in **Unfiled**, its feed has no audio
episodes, which usually means you copied the show's web page instead of its
RSS feed. To keep either kind in one of your folders, see
[Organize Windows feeds](#organize-windows-feeds).

<!-- Verified from: platform/windows/plain_rss/domains/feeds/addresses.py [subscription_address, is_youtube_feed]; platform/windows/plain_rss/domains/feeds/rss.py [FeedFetcher.fetch_new]; platform/windows/plain_rss/domains/library/sections.py [built_in]; checked 2026-12-13 that youtube.com/@AndroidDevelopers resolves to its channel feed -->

#### Add an iOS or Android subscription

1. Tap **Add Feed**, or **Add Your First Feed** in an empty library.
1. Enter the feed address, or the website's address, under **Feed URL**.
1. Tap **Add** and wait for the download, or **Cancel** to dismiss the prompt.

The feed is saved after a successful fetch. When the address is a web page
rather than a feed, the app subscribes to the feed that page advertises; if
the page advertises none, the app reports that no RSS or Atom feed was found.
Duplicate feeds are rejected. Wait for an existing refresh to finish before
adding another feed.

On iOS 1.1.0 and Android 1.1.2, you can also enter a YouTube channel or playlist
address, such as `youtube.com/@name`, `youtube.com/channel/…`, or
`youtube.com/playlist?list=…`. The app subscribes to the feed YouTube publishes
for it, which lists the most recent videos. No YouTube account is involved. If
YouTube answers a channel's `@name` address with a consent page instead of the
channel, the app reports that no feed was found; use the channel's
`youtube.com/channel/…` address instead.

<!-- Verified from: platform/ios/plain RSS/ContentView.swift [AddFeedSheet, addFeed]; platform/ios/plain RSS/FeedFetcher.swift [fetchNew, FeedDiscovery]; platform/ios/plain RSS/MediaFeeds.swift [YouTubeAddress]; platform/ios/plain RSS/FeedParser.swift [FeedError]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/Dialogs.kt [AddFeedDialog]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [addFeed]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/network/FeedFetcher.kt [fetchNew]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/model/ReaderModels.kt [FeedException] -->

### Refresh subscriptions

On Windows, choose **Feeds > Refresh** or **Refresh** above the article list. On
iOS and Android, tap **Refresh** in the feed list or pull down on the article
list. New and updated entries appear after downloads complete. Network access is
required. A publisher may provide only a limited set of recent articles.

On iOS 1.2.0 and Android 1.2.0, a feed that has stopped publishing shows a
warning under its address in the feed list: **No new articles since** and the
date of its newest article, or **No articles** when the feed loads but lists
none. The warning appears after three months without a new article. Change the
time, or turn the warning off, with **Warn about quiet feeds** in Settings. A
feed that has never loaded shows no warning, because the refresh reports its
error.

<!-- Verified from: platform/windows/plain_rss/gui/views/root_window/window.py [refresh_feeds]; platform/ios/plain RSS/ContentView.swift [refreshAllFeeds, articleList, feedRow]; platform/ios/plain RSS/FeedActivity.swift [FeedActivity, QuietFeedWarning]; platform/ios/plain RSS/FeedListRows.swift [QuietFeedLabel]; platform/ios/plain RSS/ReaderSettings.swift [FeedArticleMerger]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt [FeedsPane, ArticlesPane]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [refreshAllFeeds]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/ReaderLibrary.kt [mergeArticles]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/FeedActivity.kt [FeedActivity]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt [FeedRowItem, QuietFeedLabel] -->

### Read and open articles

1. Select a feed, folder, or article filter.
1. Select an article to read its preview or saved content.
1. On Windows, choose **Article > Open article** or **Open original article**
   in the preview. On iOS and Android, use **Open full article** when it is
   available.

Original links open outside the reader. The publisher controls the full
article, availability, and any access requirements. On iOS and Android, opening
an article marks it read; saved article text remains available offline.

On iOS 1.1.0 and Android 1.1.2, a YouTube video shows its description and, after
you allow images, its thumbnail; the button reads **Watch video** and opens the
video outside the reader. An article with an attachment, such as a podcast
episode, begins with a **Play audio**, **Play video**, **Open image**, or
**Open attachment** link that opens the file outside the app. The app has no
built-in audio or video player.

<!-- Verified from: platform/windows/plain_rss/gui/views/root_window/window.py [_open_selected_article]; platform/windows/plain_rss/gui/views/root_window/panes/preview.py; platform/ios/plain RSS/ContentView.swift [ArticleDetailView]; platform/ios/plain RSS/ReaderSettings.swift; platform/ios/plain RSS/FeedParser.swift [RSSFeedParser]; platform/ios/plain RSS/MediaFeeds.swift [MediaEntryContent]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt [ArticleDetailPane]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [selectArticle]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/MainActivity.kt [openExternalUrl] -->

### Search, mark, and star articles

- Use **Search articles** to match titles and summaries within the selected
  feed, folder, or filter.
- On iOS and Android, swipe an article to use its read/unread or star/unstar
  action. The reader's **Star** button also toggles whether an article is
  starred. On Android, each article in the list also has **Mark Read** and
  **Star** buttons.
- On iOS and Android, choose **Mark All as Read**, then confirm
  **Mark as Read**, to mark the articles currently shown, including the active
  search filter.
- Choose **Unread** or **Starred** to focus the article list.

On iOS 1.2.0 and Android 1.2.0, an unread article has a dot beside it and a
bold title. Once read, the dot goes and the title is dimmed. VoiceOver and
TalkBack say “Unread” for unread articles.

Stars protect articles from retention cleanup, but not from removal of their
entire feed. On Windows, use **Search articles**, the reader’s **Mark unread**
or **Star** button, and **Article > Mark visible as read…**. Selecting a story
marks it read. The latter menu command asks for confirmation and applies to the
current search results.

<!-- Verified from: platform/ios/plain RSS/ContentView.swift [visibleArticles, articleList, markVisibleAsRead, ArticleDetailView]; platform/ios/plain RSS/ReaderSettings.swift [excess]; platform/windows/plain_rss/gui/views/root_window/window.py; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [visibleArticles, markVisibleAsRead]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt [ArticlesPane, SwipeableArticleRow, ArticleRowItem, ArticleDetailPane]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/ReaderLibrary.kt [excessArticles] -->

### Organize Windows feeds

Choose **Folders > New folder…** to create a folder. Select a subscription and
choose **Feeds > Move to folder…** or **Rename feed…**. To rename or remove a
folder, select it in the sidebar and use **Folders**. Removing a folder moves
its feeds to **Unfiled** and keeps their articles.

You can also drag a subscription in the sidebar onto a folder, or onto a feed
in that folder, to move it there. The folder is highlighted when the feed can
go there. Drag a feed onto **Unfiled**, **Podcasts**, or **YouTube** to take it
out of your folders; each group takes only feeds of its own kind.

On Windows 1.1.0, podcasts and YouTube subscriptions have their own groups in
the sidebar, after **Unfiled**. All three groups come before your own
folders. A podcast or a YouTube channel or playlist that
is in no folder is listed under **Podcasts** or **YouTube** instead of
**Unfiled**. Each group has its own outline icon (a tray, a microphone, and a
play button) so it stands apart from your folders. The groups collapse like
folders and cannot be renamed or removed,
and a new folder cannot be named **Unfiled**, **Podcasts**, or **YouTube**. The
app decides what a podcast or YouTube feed is as described under
[Organize iOS and Android feeds](#organize-ios-and-android-feeds); subscriptions
from an earlier version move to their group after the next refresh. In
**Move to folder…**, **Podcasts** or **YouTube** takes the place of **Unfiled**
for such a feed, and removing its folder returns it to its group. A folder you
already named **Podcasts** or **YouTube** lists those feeds instead of a second
group with that name. OPML export writes the two groups as folders with those
names.

A folder or group that holds no feed is still listed unless you turn off
**Show empty folders** in Settings; see
[Change Windows display preferences](#change-windows-display-preferences).
With it off and every subscription in **Unfiled**, the sidebar lists the
subscriptions on their own.

The sidebar lists each subscription under its folder, and subscriptions in no
folder under **Unfiled**. A folder shows the unread total of its subscriptions.
Click the arrow beside a folder to collapse or expand it, or select the folder
and press the Left or Right arrow key. A collapsed folder keeps its unread
total, and the app remembers which folders are collapsed. Clicking a folder's
name shows the articles from all its subscriptions.

<!-- Verified from: platform/windows/plain_rss/gui/views/root_window/library_dialogs.py; platform/windows/plain_rss/domains/library/reader.py; platform/windows/plain_rss/gui/views/root_window/panes/subscriptions.py [_rows, set_folder_collapsed, mousePressEvent, keyPressEvent]; platform/windows/plain_rss/config/settings.py [collapsed_folders] -->

### Organize iOS and Android feeds

1. Tap **Folders** from the feed list.
1. Enter a folder name and use the add/save control. Names must be unique
   ignoring case, contain 1–80 characters after trimming, and not be
   **Unfiled**, **Podcasts**, or **YouTube**.
1. Open the feed's menu and choose **Move to folder**, then the folder, or
   **Unfiled** to take the feed out of its folder. On iOS this is the feed's
   context menu; on Android it is the options button beside the feed.

The folder manager also provides rename and removal controls. Removing a folder
keeps its feeds and articles, moving the feeds to **Unfiled**. The feed's menu
has **Rename…**; enter a nonblank **Feed name** and choose **Save**.
A later refresh keeps the name you chose.

On iOS 1.2.0 and Android 1.2.0, each folder and **Unfiled** show the unread
total of their feeds and, when they hold feeds, an arrow at the right. Tap the
arrow to collapse or expand the folder; tapping the folder's name still shows
its articles. A collapsed folder keeps its unread total, and the app remembers
which folders are collapsed. Adding a feed expands the group it joins so the
new feed is in view.

On iOS 1.3.0 and Android 1.3.0, podcasts and YouTube subscriptions have their
own groups. A podcast or a YouTube channel or playlist that is in no folder is
listed under **Podcasts** or **YouTube** instead of **Unfiled**. Each group
shows an unread total and collapses like a folder; tapping its name shows the
articles of its feeds. The groups cannot be renamed or removed. A group or
folder that holds no feed is still listed; to hide empty ones, including
**Unfiled** and your own folders, turn off **Show empty folders** in
**Settings**.

The app treats a feed as a podcast when at least half of its entries carry an
audio or video attachment, and as a YouTube feed when it is the feed YouTube
publishes for a channel or playlist. Subscriptions added in an earlier version
move to their group after the next refresh. You can still move such a feed into
a folder of your own; in its **Move to folder** menu, **Podcasts** or
**YouTube** takes the place of **Unfiled**, and removing the folder returns the
feed to its group. If you already have a folder named **Podcasts** or
**YouTube**, the app lists those feeds in your folder instead of adding a
second group with the same name.

<!-- Verified from: platform/ios/plain RSS/ReaderSettings.swift [FolderManagerView, folderName, remove]; platform/ios/plain RSS/ContentView.swift [feedRow, renameFeed, apply]; platform/ios/plain RSS/Item.swift [rename, adoptPublisherTitle]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/Dialogs.kt [FolderManagerDialog]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt [FeedRowItem]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/ReaderLibrary.kt [validateFolderName, removeFolder]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [renameFeed, applyFetchedFeed, toggleFolderCollapsed]; platform/ios/plain RSS/ContentView.swift [folderRow, toggleFolder, builtInGroup]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt [FilterRowItem, BUILT_IN_SECTIONS]; platform/ios/plain RSS/FeedSections.swift; platform/ios/plain RSS/MediaFeeds.swift [PodcastFeeds, isFeed]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/FeedSections.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/MediaFeeds.kt [PodcastFeeds, isFeed] -->

### Remove a subscription

On Windows, select a feed and choose **Feeds > Remove feed**. Confirm removal to
delete that subscription and all of its saved articles, including stars.

On iOS and Android, open the feed's menu, choose **Remove feed…**, and confirm
**Remove feed**. This deletes all saved articles in that feed, including stars.
Adding the feed again cannot guarantee recovery of older articles.

<!-- Verified from: platform/windows/plain_rss/gui/views/root_window/window.py [_edit_feed]; platform/ios/plain RSS/ContentView.swift; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt [FeedRowItem]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [removeFeed]; platform/android/app/src/main/res/values/strings.xml -->

### Read media and control images on Windows

Open a YouTube entry and choose **Watch video** to watch it in your browser.
Podcast and other enclosure links open in the external application Windows
selects. Reader images start hidden. Choose **Load images** and confirm to
contact the image servers for this article. **Hide images**, switching articles,
or leaving the app revokes permission. On Windows, **Help > Privacy Policy**
opens the Privacy Policy page.

<!-- Verified from: platform/windows/plain_rss/domains/feeds/rss.py; platform/windows/plain_rss/gui/views/root_window/panes/preview.py; platform/windows/plain_rss/gui/events/reader_images.py; platform/windows/plain_rss/gui/app.py -->

### Control iOS and Android reader images

Remote reader images are off by default. Tap **Load images**, read the notice,
and confirm **Load images** to allow them for that article. Tap **Hide images**
to revoke permission. Leaving the article or backgrounding the app also resets
permission. Scripts and other remote content remain blocked.

Image requests contact external servers, which may receive your IP address and
image URLs. Feed refreshes also contact publishers. On iOS 1.2.0 and Android
1.2.0, **More > Privacy Policy** opens the app's privacy policy at
<https://plaintxtoffice.com/apps/plain-rss/privacy/> in your browser. On iOS
1.3.0 it is under **Settings > About > Privacy Policy**; Android 1.3.0 has it in
both places. On
Android, **Send Feedback** has the same link, and the app shows the address if
no browser can open it.

<!-- Verified from: platform/ios/plain RSS/ArticleDetailView.swift; platform/ios/plain RSS/PrivateArticleReader.swift; platform/ios/plain RSS/ContentView.swift [privacyPolicyButton]; platform/ios/plain RSS/ReaderSettings.swift [AppLinks]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt [ArticleDetailPane]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [allowImagesForCurrentArticle, selectArticle, onAppBackgrounded]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PrivateArticleReaderView.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/Feedback.kt [PRIVACY_URL, openPrivacyPolicy]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt [FeedsPane] -->

## Settings and Preferences

### Change Windows display preferences

Choose **File > Settings...** to change these settings. Choose **OK** to keep
your changes; they persist between runs.

| Setting | Default | Choices or behavior |
| --- | --- | --- |
| **Appearance** | System | System, Light, or Dark. **System** follows the Windows light or dark mode and changes as soon as you switch it. |
| **Article dates** | Month first, 12-hour | Choose **Date and Time Format…** to set the date order, the clock, and "3 hours ago" for the past week. |
| **Article list order** | Newest first | Newest first, Oldest first, Title, or Unread first, for the middle list. |
| **Sidebar feed order** | Title | Title, Unread count, or Recently refreshed, for feeds inside each folder. |
| **Show empty folders** | On | Lists folders and groups that hold no feed. Turn it off to hide them. |
| **Refresh on opening or returning** | On | Checks feeds when you open or return to the app, at most once every 15 minutes. |
| **Unstarred articles per feed** | 200 | 50, 100, 200, 500, or 1000, plus every starred article. |

In **Date and Time Format…**, choose a **Date order** (**Month first**, **Day
first**, or **Year first**) and a **Clock** (**12-hour** or **24-hour**). Turn
on **Show the past week as "3 hours ago"** to show recent dates that way.
**Preview** shows the result as you choose. Choose **OK** in both windows to
keep it. Settings saved by version 1.1.2 or earlier carry over.

In the article list, click **Article** or **Published** to sort, and drag
column headers to reorder them. Column order, sort column, and direction
persist between runs.

A changed article limit takes effect on the next refresh for feeds using
retention. **Apply limit to existing articles…** asks before enabling retention
and deleting excess unstarred articles across the library. Subscriptions
carried forward from an older Windows installation are exempt until you apply
the limit.

The Settings dialog also shows the app's version, with **Send Feedback…** and
**About PlainRSS…** below it.

<!-- Verified from: platform/windows/plain_rss/config/settings.py; platform/windows/plain_rss/gui/views/settings/settings_dialog.py; platform/windows/plain_rss/gui/views/root_window/panes/articles.py -->

### Change iOS and Android preferences

Open **More > Settings**. Changes persist automatically; tap **Done** to close.

| Setting | Default | Choices or behavior |
| --- | --- | --- |
| **Articles per feed** | 200 | 50, 100, 200, 500, or 1,000 unstarred articles, plus all stars. |
| **Refresh when app opens** | On | Automatically checks on opening or returning, at most once per 15 minutes. Turn off for manual refresh only. |
| **Warn about quiet feeds** | After 3 months | iOS 1.2.0 and Android 1.2.0: Off, After 1 month, After 3 months, After 6 months, After 1 year. |
| **Article sorting** | Newest first | Newest first, Oldest first, Title, Unread first. |
| **Feed sorting** | Title | Title, Unread count, Recently refreshed. |
| **Article dates** | Relative, then date | Relative, then date; Relative; Date; Date and time. |
| **Appearance** | System | iOS 1.3.0 and Android 1.3.0: System follows the device; Light and Dark keep that look. |
| **Show empty folders** | On | iOS 1.3.0 and Android 1.3.0: lists folders and groups that hold no feed. Turn it off to hide them. |

On iOS 1.3.0, **Appearance** is the first section of Settings. On iOS 1.3.0 and
Android 1.3.0, Settings ends with **Send Feedback** and **About**. **About**
shows the app icon, the version and build number, and links to the website,
Privacy Policy, Terms of Service, User Manual, and **Send Feedback**.

Dates use the device locale and time zone. Missing dates show **Date
unavailable** and follow dated articles in chronological sorting.

On iOS 1.2.0 and Android 1.2.0, Settings keeps its explanations short. The
**Storage** section links to the privacy policy on plaintxtoffice.com, which
explains in full what the app keeps on your device.

<!-- Verified from: platform/ios/plain RSS/ReaderSettings.swift [ReaderSettingsView, DateDisplay, ReaderLibrary, AppLinks]; platform/ios/plain RSS/FeedActivity.swift [QuietFeedWarning]; platform/ios/plain RSS/ContentView.swift [refreshIfStale]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/Dialogs.kt [SettingsDialog]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/model/ReaderModels.kt [ReaderPreferences, QuietFeedWarning]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/data/PreferencesRepository.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [refreshIfStale]; platform/android/app/src/main/res/values/strings.xml -->

### Apply iOS and Android retention limits

Changing **Articles per feed** alone deletes nothing. New feeds use retention;
older exempt feeds remain exempt. Feeds already using retention adopt the
selected limit on their next successful refresh.

To clean up existing feeds immediately, choose **Apply limit to existing
articles…**, then confirm **Delete excess unstarred articles**. This enables
retention for every existing feed. Stars are kept in addition to the limit.
Cleanup cannot be undone, and older articles may no longer be on the server.

<!-- Verified from: platform/ios/plain RSS/ReaderSettings.swift [ReaderSettingsView]; platform/ios/plain RSS/ContentView.swift [applyRetention]; platform/ios/plain RSS/Item.swift; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/Dialogs.kt [SettingsDialog]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [applyRetentionToFeed, applyRetentionToAllFeeds]; platform/android/app/src/main/res/values/strings.xml -->

## Importing and Exporting

### Import and export Windows subscriptions

1. Choose **File > Export JSON...**.
1. Select the destination filename and save.
1. Check the status bar for the export destination or an error dialog.

The output uses a `.json` extension and contains subscription titles and URLs,
not articles or display settings. Example:

```json
[
  {
    "title": "Example feed",
    "url": "https://example.com/feed.xml"
  }
]
```

Writing to an existing destination replaces its contents after the save dialog
is accepted.

Choose **File > Import OPML…** to bring over subscriptions and folders from
another reader. After refreshing, the import summary counts added, duplicate,
invalid, and failed downloads. **File > Export OPML…** saves titles, addresses,
and folder assignments. Both mobile apps can import this export.

Some apps, such as Pocket Casts, put every subscription in one container named
**feeds**. Windows 1.1.0 does not turn that container into a folder, so those
feeds land in **Unfiled**, **Podcasts**, or **YouTube**.

<!-- Verified from: platform/windows/plain_rss/gui/views/root_window/window.py [_export_json]; platform/windows/plain_rss/gui/views/root_window/library_dialogs.py; platform/windows/plain_rss/domains/feeds/subscriptions.py [SubscriptionRepository] -->

### Import iOS and Android subscriptions

1. Choose **More > Import OPML…**, or **Import from Another App** in an empty
   library.
1. Select an OPML file using the file picker.
1. Review **Import Complete** for added, duplicate, invalid, or failed feeds.

The importer reads feed outlines with `xmlUrl`, accepts HTTP/HTTPS feed URLs,
and skips known URLs and duplicates in the file. Valid new subscriptions are
saved and then refreshed. A failed refresh does not mean the subscription was
not imported. Folder outlines can recreate folder assignments; nested input
uses the innermost enclosing folder rather than a nested folder hierarchy.

Some apps, such as Pocket Casts, put every subscription in one container named
**feeds**. iOS 1.3.0 and Android 1.3.0 do not turn that container into a
folder, so those feeds land in **Unfiled**, **Podcasts**, or **YouTube**. A
podcast shows in **Unfiled** until its first refresh finishes, which the import
starts by itself.

<!-- Verified from: platform/ios/plain RSS/OPML.swift [OPMLParser]; platform/ios/plain RSS/ContentView.swift [importOPML, folderID]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/OpmlCodec.kt [OpmlParser]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [importOpml]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/ReaderLibrary.kt [importSummaryText]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt [FeedsPane] -->

### Export iOS and Android subscriptions

Choose **More > Export OPML…**, then save the file at the destination offered by
the device. The default filename is **PlainRSS Subscriptions**. Export includes
feed titles, URLs, and folder grouping for feeds; it does not export article
text, read status, or stars. Empty folders have no feed records to export. On
iOS 1.3.0 and Android 1.3.0, feeds in the **Podcasts** and **YouTube** groups
are exported in folders with those names, and importing such a file puts them
back in the groups. The system file picker handles destination and replacement
choices.

Use OPML when moving subscriptions between Windows, iOS, and Android. Windows
also supports its original JSON export.

<!-- Verified from: platform/ios/plain RSS/ContentView.swift [exportFeeds]; platform/ios/plain RSS/OPML.swift [OPMLWriter]; platform/windows/plain_rss/domains/feeds/subscriptions.py [SubscriptionRepository]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/MainActivity.kt [exportOpmlLauncher, writeOpmlToUri]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [exportOpml]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/OpmlCodec.kt [OpmlWriter] -->

## Commands and Shortcuts

| Platform | Command or control | Effect |
| --- | --- | --- |
| Windows | **Feeds > Add feed** | Subscribe to a URL. |
| Windows | **Feeds > Refresh** | Refresh all subscriptions. |
| Windows | **Feeds > Remove feed** | Confirm removal of the selected subscription and its articles. |
| Windows | **Article > Open article** | Open the selected article in the browser. |
| Windows | **File > Settings...** | Change reader, sorting, refresh, and retention preferences. **Send Feedback…** and **About PlainRSS…** are at the end. |
| Windows | **File > Export JSON...** | Save the subscription list. |
| Windows | **Help > Keyboard Shortcuts** | List every keyboard shortcut. |
| Windows | **Help > Privacy Policy** | Open the Privacy Policy page in the browser. |
| Windows | **Help > Send Feedback...** | Open the feedback window. |
| Windows | **Help > About PlainRSS** | Show the version and links to the website, Privacy Policy, Terms of Service, User Manual, and Send Feedback. |
| Windows | **File > Quit** | Close the application. |
| iOS | **More**, swipe actions, and feed context menus | Access import/export, preferences, privacy, read/star controls, and feed organization. |
| Android | **More**, swipe actions, article buttons, and feed options buttons | Access import/export, preferences, privacy, feedback, read/star controls, and feed organization. |

On Windows, choose **Help > Keyboard Shortcuts** (Ctrl+/) to see every
keyboard shortcut. The list is read from the app's menus each time it opens,
so it always matches the keys the app uses. Menus also show each command's
shortcut beside it. Press Ctrl+Q or Alt+F4 to close PlainRSS. It has no
command-line options for tasks. Dedicated iOS and Android keyboard shortcuts are
not declared in the inspected interfaces.

<!-- Verified from: platform/windows/plain_rss/gui/views/root_window/window.py; platform/windows/plain_rss/gui/feedback.py [add_feedback_action]; platform/windows/plain_rss/main.py; platform/ios/plain RSS/ContentView.swift; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt -->

## Your Data Files

### Locate Windows files

Where the Windows app keeps its files depends on how it was installed:

| Setup | Data folder |
| --- | --- |
| Installed with the installer | `%LOCALAPPDATA%/plain-rss/` |
| Microsoft Store | `%LOCALAPPDATA%/Packages/<the app's package folder>/LocalCache/Local/plain-rss/` |

Inside the data folder:

| File | Location |
| --- | --- |
| Subscriptions, folders, articles, read status, and stars | `data/library.sqlite3` |
| Display preferences | `data/settings.json` |
| Application log | `logs/rss_reader.log` |

Uninstalling the installer version leaves `%LOCALAPPDATA%/plain-rss/` in
place. Uninstalling the Microsoft Store version removes its data folder.

Use the application controls to change subscriptions and preferences. Manual
editing is not required. On first use, Windows imports subscriptions from the
earlier `subscriptions.json` file. Saved articles and reading state remain
available after restarting offline. If the library cannot open, choose **Retry**
or **Continue without saving articles** for a temporary session.

<!-- Verified from: platform/windows/plain_rss/config/path_handler.py [resolve_storage, PORTABLE_DATA_DIR_NAME]; platform/windows/plain_rss/config/logging/log_config.py; platform/windows/plain_rss/domains/library/store.py; platform/windows/plain_rss/gui/app.py; platform/windows/scripts/advanced_installer/README.md -->

### Understand iOS storage

Subscriptions, folders, saved article text, read status, and stars live in the
app's on-device library, inside the app's private storage. Preferences persist
on the device. The library is not a temporary cache; it remains available
offline. Neither is at a user-editable path; use app controls to change them,
and OPML to transfer subscriptions. Your feeds, articles, and settings are
included in iCloud and computer backups of your iPhone or iPad
when you have those turned on.

Reader images use temporary memory and nonpersistent website storage; there is
no persistent image-cache clearing control. External browsers and exported
files have their own storage outside the reader.

<!-- Verified from: platform/ios/plain RSS/Item.swift; platform/ios/plain RSS/PlainRSSApp.swift; platform/ios/plain RSS/ReaderSettings.swift; platform/ios/plain RSS/PrivateArticleReader.swift -->

### Understand Android storage

Subscriptions, folders, saved article text, read status, and stars live in one
library file in the app's private storage on the device. Preferences are kept
separately in the app's private preferences. The library is not a temporary
cache; it remains available offline. Neither is at a user-editable path; use
app controls to change them, and OPML to transfer subscriptions.

The app allows Android's cloud backup and device-to-device transfer to include
the library and preferences. Whether a backup is made depends on the backup
settings of your device. Uninstalling the app removes its local storage.

Reader images use temporary memory only and the article reader keeps no
website storage; there is no persistent image-cache clearing control. External
browsers and exported files have their own storage outside the reader.

<!-- Verified from: platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/MainActivity.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/storage/LibraryStore.kt [FileLibraryStore]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/data/PreferencesRepository.kt [SharedPreferencesRepository]; platform/android/app/src/main/AndroidManifest.xml [allowBackup]; platform/android/app/src/main/res/xml/backup_rules.xml; platform/android/app/src/main/res/xml/data_extraction_rules.xml; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PrivateArticleReaderView.kt; platform/android/app/src/main/res/values/strings.xml [settings_storage_library_note] -->

## Troubleshooting

| Symptom | Likely Cause | Resolution |
| --- | --- | --- |
| Windows rejects a feed URL | Invalid address or unsupported scheme | Enter a website or feed address using HTTP or HTTPS. |
| A feed already exists | The URL is already subscribed | Select the existing feed instead of adding it again. |
| iOS or Android reports an insecure connection | The server uses blocked HTTP | Try the publisher's HTTPS feed URL. |
| iOS or Android reports that no RSS or Atom feed was found | The address is a web page that advertises no feed | Enter the address of the feed itself. |
| Adding or importing on iOS or Android asks you to wait | A refresh is in progress | Wait for it to finish, then retry. |
| Feed refresh fails | Network, server, or feed parsing error | Check the displayed error and feed address, then retry Refresh. |
| Windows cannot save display settings | The settings file cannot be written | Check access to the data folder and retry. |
| iOS or Android shows **Your data couldn't be opened** | The persistent library could not be opened | Choose **Retry**. **Continue Without Saving** uses temporary storage; changes made in that mode will not persist. Existing saved data is left untouched. |
| iOS or Android images are absent | Remote images are disabled or a resource is rejected | Use Load images for the current article. Unsupported, oversized, or failed images may remain absent; open the original article if needed. |
| OPML import rejects a file | It is not a valid OPML document | Export OPML from the source reader; renaming another format does not convert it. |

<!-- Verified from: platform/windows/plain_rss/gui/views/root_window/window.py; platform/windows/plain_rss/domains/feeds/rss.py; platform/ios/plain RSS/ContentView.swift; platform/ios/plain RSS/StorageRecovery.swift; platform/ios/plain RSS/PrivateArticleReader.swift; platform/ios/plain RSS/OPML.swift; platform/ios/plain RSS/FeedParser.swift [FeedError]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/model/ReaderModels.kt [FeedException, OpmlException]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [addFeed, importOpml, continueWithoutSaving]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/Dialogs.kt [StorageRecoveryDialog]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/network/FeedFetcher.kt [HttpReaderImageFetcher]; platform/android/app/src/main/res/values/strings.xml -->

## FAQ

### Can I read offline?

On iOS and Android, previously saved article text remains available offline.
Remote images, new refreshes, and external article links need network access.
Windows also keeps downloaded article text available after restarting offline.

<!-- Verified from: platform/ios/plain RSS/ReaderSettings.swift; platform/windows/plain_rss/gui/views/root_window/window.py; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/storage/LibraryStore.kt; platform/android/app/src/main/res/values/strings.xml [settings_storage_library_note] -->

### Does export preserve my whole library?

No. Windows JSON export saves subscription titles and URLs. OPML on Windows,
iOS, and Android exports subscriptions and their folder grouping, not article
contents, read state, or stars.

<!-- Verified from: platform/windows/plain_rss/domains/feeds/subscriptions.py [SubscriptionRepository]; platform/ios/plain RSS/OPML.swift [OPMLWriter]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/OpmlCodec.kt [OpmlWriter] -->

### Do Windows, iOS, and Android synchronize automatically?

No cross-device synchronization or shared account workflow is implemented in
the inspected applications. Each platform stores its own subscriptions and
preferences locally.

<!-- Verified from: platform/windows/plain_rss/main.py; platform/windows/plain_rss/config/path_handler.py; platform/ios/plain RSS/PlainRSSApp.swift; platform/ios/plain RSS/Item.swift; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/MainActivity.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/storage/LibraryStore.kt -->

### Will starring an article keep it forever?

On Windows, iOS, and Android, stars are exempt from retention cleanup. Removing
the feed still deletes its starred articles. OPML export is not an article
backup.

<!-- Verified from: platform/ios/plain RSS/ReaderSettings.swift; platform/ios/plain RSS/ContentView.swift; platform/ios/plain RSS/OPML.swift; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/ReaderLibrary.kt [excessArticles]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [removeFeed] -->

## Feedback

To report a bug or request a feature, email
[feedback@plaintxtoffice.com](mailto:feedback@plaintxtoffice.com), use the
web form at <https://plaintxtoffice.com/feedback/>, or open an issue in
[GitHub Issues](https://github.com/PlainTxtOffice/plain-rss/issues), since
PlainRSS is open source.

<!-- Verified from: dev-docs/APPS.md (plaintxtoffice_manager) [Source and repositories: PlainRSS open source]; gh repo view PlainTxtOffice/plain-rss [hasIssuesEnabled] -->

Each app also has a feedback window:

| Platform | How to open feedback |
| --- | --- |
| iOS | On iOS 1.3.0, choose **Send Feedback** in the feed list's bottom toolbar, or **Send Feedback** in Settings or the About screen. Earlier versions: **More > Send Feedback**. |
| Android | On Android 1.3.0, choose **Send Feedback** at the end of the feed list, or **Send Feedback** in Settings or the About screen. It is also in **More**. |
| Windows | Choose **Help > Send Feedback...**, or **Send Feedback…** in Settings or the About window. |

- **Report a Bug** and **Request a Feature** open a draft in your email app,
  addressed to `feedback@plaintxtoffice.com`. The draft already contains the app
  version and your system version; on iOS it also contains the device model.
  Your feeds and articles are not added; include a feed address yourself if the
  problem involves one.
- **Use the Web Form** opens <https://plaintxtoffice.com/feedback/> in your
  browser, for when you have no email app.

iOS and Android versions before 1.3.0 label the buttons **Report a bug**,
**Request a feature**, and **Open contact form**, which opens
<https://plaintxtoffice.com/contact/>. Nothing is sent unless you send it. If
there is no email app or no browser, the app shows a message naming the other
option.

<!-- Verified from: platform/ios/plain RSS/Feedback.swift [Feedback, FeedbackView]; platform/ios/plain RSS/ContentView.swift [showingFeedback]; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/Feedback.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/Dialogs.kt [FeedbackDialog]; platform/android/app/src/main/res/values/strings.xml; platform/windows/plain_rss/gui/feedback.py [FeedbackDialog, add_feedback_action]; platform/windows/plain_rss/gui/views/root_window/window.py -->

## Glossary

- **Feed:** an RSS or Atom stream published by a website.
- **Subscription:** a feed address saved in the reader.
- **OPML:** an XML subscription-list format used by the Windows, iOS, and
  Android import/export tools.
- **Star:** a marker for an article you want to keep
  accessible and exempt from normal retention cleanup.
- **Retention:** the limit on unstarred articles kept per
  enabled feed.
- **Unfiled:** feeds that are not assigned to an existing
  folder.

<!-- Verified from: platform/windows/plain_rss/domains/feeds/rss.py; platform/ios/plain RSS/OPML.swift; platform/ios/plain RSS/ReaderSettings.swift; platform/ios/plain RSS/ContentView.swift; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/OpmlCodec.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/ReaderLibrary.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt -->
