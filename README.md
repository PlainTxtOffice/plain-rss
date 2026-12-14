<!-- last_updated: 2026-12-13 -->
<!-- Authoring guidance: dev-docs/specs/README_SPEC.instructions.md -->
<!-- rumdl-disable MD033 MD041 -->
<p align="center">
  <img src="assets/icons/icon-github-readme.svg" alt="PlainRSS icon" width="96">
</p>

<h1 align="center">PlainRSS</h1>

<p align="center">
  A private, quiet reader for the websites you choose. Follow their RSS and
  Atom feeds and read new articles in one place, with no account.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/PlainTxtOffice/plain-rss" alt="MIT license"></a>
  <a href="https://play.google.com/store/apps/details?id=com.plaintxtoffice.plainrss"><img src="https://img.shields.io/badge/platform-Android-3DDC84" alt="Platform: Android, on Google Play"></a>
  <a href="https://apps.apple.com/app/id6837553488"><img src="https://img.shields.io/badge/platform-iOS-3DDC84" alt="Platform: iOS, on the App Store"></a>
  <a href="https://github.com/PlainTxtOffice/plain-rss/releases/tag/v1.0.0"><img src="https://img.shields.io/badge/platform-Windows-3DDC84" alt="Platform: Windows, on GitHub releases"></a>
  <a href="https://github.com/PlainTxtOffice/plain-rss/actions/workflows/android-build.yml"><img src="https://github.com/PlainTxtOffice/plain-rss/actions/workflows/android-build.yml/badge.svg?branch=main" alt="Android build status"></a>
  <a href="https://github.com/PlainTxtOffice/plain-rss/actions/workflows/ios-build.yml"><img src="https://github.com/PlainTxtOffice/plain-rss/actions/workflows/ios-build.yml/badge.svg?branch=main" alt="iOS Simulator build status"></a>
  <a href="https://github.com/PlainTxtOffice/plain-rss/actions/workflows/ci.yml"><img src="https://github.com/PlainTxtOffice/plain-rss/actions/workflows/ci.yml/badge.svg?branch=main" alt="Windows checks status"></a>
</p>

<p align="center">
  <a href="#download">Download</a> ·
  <a href="docs/USER_MANUAL.md">User manual</a> ·
  <a href="https://plaintxtoffice.com/apps/plain-rss/privacy/">Privacy</a>
</p>
<!-- rumdl-enable MD033 MD041 -->

---

## About

PlainRSS brings updates from the websites you choose into one quiet reader,
with no account, no ads, and no feed service in between. Subscribe to a site's
feed, refresh when you want to see what is new, and read the articles in a
clean reader. Your subscriptions and downloaded articles are stored on your own
device. PlainRSS is available for Windows, Android, and iOS on iPhone and iPad.

<!-- Verified from: platform/ios/plain RSS/ContentView.swift; platform/ios/plain RSS/Item.swift; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/storage/LibraryStore.kt; dev-docs/website/privacy_page.md -->

## Why RSS

Many websites publish an RSS or Atom feed: a simple list of their newest
articles. A feed reader checks those lists for you, which changes how you
follow the news. You see what the sites you subscribed to published, in the
order you choose, and nothing else. Instead of visiting each site to see what
is new, you refresh once and every subscription is brought up to date
together. Many investor relations sites also publish their press releases,
filings, and event announcements as RSS feeds, so a company's news shows up
the next time you refresh after it posts.

- **Fewer distractions:** no algorithmic feed, no ads, and no engagement tricks
- **Your sources in one place:** every subscription brought up to date with one
  refresh
- **Company news as it is published:** press releases, filings, and event
  announcements from the companies you follow

By default, PlainRSS refreshes when you open or return to the app, at most
once every 15 minutes; you can turn that off in Settings and refresh only when
you choose. It does not check feeds in the background, so new articles arrive
when you open it.

<!-- Verified from: platform/ios/plain RSS/ContentView.swift [refreshIfStale]; platform/ios/plain RSS/ReaderSettings.swift; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/viewmodel/ReaderViewModel.kt [refreshIfStale, onAppForegrounded] -->

## Features

PlainRSS includes:

- Subscription with a feed address, or with a website's address when you do
  not know the feed, which the app finds on the page
- YouTube channels and playlists followed by their address, and podcast
  episodes and other attachments opened in the app of your choice
- A clean reader for downloaded articles, offline too, with the original story
  a click or tap away
- All, unread, and starred article lists, with search of titles and summaries
- Unread articles marked with a dot and a bold title, and read articles dimmed
- Folders for your feeds, with your own names, folded away when you want
- A warning when a feed has stopped publishing, after a time you choose in
  Settings
- Pull to refresh and swipe actions on Android and iOS, and drag and drop of
  feeds into folders on Windows
- Your choice of sorting, date format, and article limit per feed, with starred
  articles always kept
- Remote images off until you load them for an article, and scripts always
  blocked
- OPML import and export of subscriptions, to and from other readers
- Bug reports and feature requests sent from inside the app

<!-- Verified from: platform/ios/plain RSS/ContentView.swift; platform/ios/plain RSS/ReaderSettings.swift; platform/ios/plain RSS/OPML.swift; platform/ios/plain RSS/FeedFetcher.swift; platform/ios/plain RSS/PrivateArticleReader.swift; platform/ios/plain RSS/Feedback.swift; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/network/FeedFetcher.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PlainRssScreen.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/Dialogs.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/PrivateArticleReaderView.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/ui/Feedback.kt; platform/android/app/src/main/kotlin/com/plaintxtoffice/plainrss/domain/OpmlCodec.kt -->

## App Screenshot

### Android

<!-- rumdl-disable MD033 -->
<p align="center">
  <a href="platform/android/assets/screenshots/article_list.png">
    <img src="platform/android/assets/screenshots/article_list.png" alt="PlainRSS on Android showing the All Articles list with search, a starred article, and read and star buttons" width="280">
  </a>
</p>
<!-- rumdl-enable MD033 -->

The iOS app uses its own navigation and controls; its screenshot will be added
when a capture is available.

### Windows

<!-- rumdl-disable MD033 -->
<p align="center">
  <a href="platform/windows/assets/screenshots/main_window.png">
    <img src="platform/windows/assets/screenshots/main_window.png" alt="PlainRSS on Windows showing subscriptions, an article list, and an article preview" width="640">
  </a>
</p>
<!-- rumdl-enable MD033 -->

## Download

| Platform | Download | Notes |
| --- | --- | --- |
| Android | [Google Play](https://play.google.com/store/apps/details?id=com.plaintxtoffice.plainrss) | Requires Android 8.0 or later. |
| Windows | [Microsoft Store](https://apps.microsoft.com/detail/9NFLC9PST2Q9) | For 64-bit Windows, with automatic updates. A paid download that supports Plain Text Office's open source projects; it is the same app as the free GitHub release. |
| Windows | [GitHub release 1.0.0](https://github.com/PlainTxtOffice/plain-rss/releases/tag/v1.0.0) | Version 1.0.0, for 64-bit Windows. Installer. |
| iOS | [App Store](https://apps.apple.com/app/id6837553488) | Version 1.2.0. Requires iOS 26.4 or later on iPhone or iPad. |

<!-- Verified from: platform/android/app/build.gradle.kts [applicationId, minSdk]; platform/ios/plain RSS.xcodeproj/project.pbxproj [MARKETING_VERSION, IPHONEOS_DEPLOYMENT_TARGET] -->

## User Manual

See the [User Manual](docs/USER_MANUAL.md) for installation availability,
setup, everyday tasks, settings, and troubleshooting.

## Feedback

Send bug reports and feature requests to
[feedback@plaintxtoffice.com](mailto:feedback@plaintxtoffice.com), through the
[contact page](https://plaintxtoffice.com/contact/), or in
[GitHub Issues](https://github.com/PlainTxtOffice/plain-rss/issues). In the
Android and iOS apps, choose **More > Send Feedback** to prepare an email with
the app and device details filled in, or to open the contact page. On
Windows, choose **Help > Send Feedback**.

## License

PlainRSS is licensed under the [MIT License](LICENSE).
Copyright © 2026 Plain Text Office LLC.
