package com.plaintxtoffice.plainrss.domain

import java.net.URI
import java.net.URLDecoder
import java.util.Locale

/**
 * Recognises YouTube addresses so a channel or playlist can be subscribed to like any feed.
 * YouTube publishes an Atom feed for every channel and playlist; no account or API key is involved.
 */
object YouTubeAddress {
  private val hosts = setOf("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com")
  private val idRegex = Regex("^[A-Za-z0-9_-]{1,64}$")

  private fun parse(url: String): URI? = try {
    URI(url.trim())
  } catch (_: Exception) {
    null
  }

  fun isYouTube(url: String): Boolean {
    val host = parse(url)?.host?.lowercase(Locale.ROOT) ?: return false
    return host in hosts || host == "youtu.be"
  }

  /**
   * The feed for a channel or playlist address that names its ID, found without a network
   * request. Returns null for anything else, including `@handle` addresses, whose feed the
   * channel page advertises.
   */
  fun feedUrl(url: String): String? {
    val uri = parse(url) ?: return null
    if (uri.host?.lowercase(Locale.ROOT) !in hosts) return null
    val path = uri.path.orEmpty().split('/').filter { it.isNotEmpty() }

    if (path.size >= 2 && path[0] == "channel" && isChannelId(path[1])) {
      return feed("channel_id", path[1])
    }
    if (path.firstOrNull() == "playlist") {
      val list = queryValue(uri.rawQuery, "list")
      if (list != null && idRegex.matches(list)) return feed("playlist_id", list)
    }
    return null
  }

  /** Whether a subscription's address is the feed YouTube publishes for a channel or playlist. */
  fun isFeed(feedUrl: String): Boolean {
    val uri = parse(feedUrl) ?: return false
    return uri.host?.lowercase(Locale.ROOT) in hosts && uri.path == "/feeds/videos.xml"
  }

  /** Whether an article link plays a video, so the reader can label its button accordingly. */
  fun isVideo(url: String): Boolean {
    val uri = parse(url) ?: return false
    val host = uri.host?.lowercase(Locale.ROOT) ?: return false
    val path = uri.path.orEmpty()
    if (host == "youtu.be") return path.length > 1
    if (host !in hosts) return false
    return path == "/watch" || path.startsWith("/shorts/") || path.startsWith("/live/")
  }

  private fun feed(name: String, value: String): String =
    "https://www.youtube.com/feeds/videos.xml?$name=$value"

  private fun isChannelId(value: String): Boolean =
    value.length == 24 && value.startsWith("UC") && idRegex.matches(value)

  private fun queryValue(rawQuery: String?, name: String): String? {
    for (pair in rawQuery.orEmpty().split('&')) {
      val key = pair.substringBefore('=')
      if (key == name && pair.contains('=')) {
        return try {
          URLDecoder.decode(pair.substringAfter('='), "UTF-8")
        } catch (_: Exception) {
          null
        }
      }
    }
    return null
  }
}

/**
 * Builds reader content for entries that describe themselves only through Media RSS, as
 * YouTube's feeds do: a thumbnail and a plain-text description.
 */
object MediaEntryContent {
  private val addressRegex =
    Regex("https?://(?:(?!&(?:lt|gt|quot);)[^\\s<>\"])+", RegexOption.IGNORE_CASE)
  private const val TRAILING_PUNCTUATION = ".,;:!?)"

  fun html(description: String?, thumbnail: String?): String? {
    val parts = mutableListOf<String>()
    if (!thumbnail.isNullOrEmpty()) {
      parts += "<p><img src=\"${HtmlText.escapeHtml(thumbnail)}\" alt=\"Video thumbnail\"></p>"
    }
    if (description != null) {
      val paragraphs = description
        .replace("\r\n", "\n")
        .split("\n\n")
        .map { it.trim() }
        .filter { it.isNotEmpty() }
      for (paragraph in paragraphs) {
        val lines = paragraph.split('\n').map { linked(HtmlText.escapeHtml(it)) }
        parts += "<p>${lines.joinToString("<br>")}</p>"
      }
    }
    return if (parts.isEmpty()) null else parts.joinToString("")
  }

  /**
   * A link that plays or opens an entry's attachment, such as a podcast episode. [labels]
   * gives the link text for audio, video, image and any other kind, in that order.
   */
  fun enclosureHtml(
    url: String,
    type: String?,
    labels: EnclosureLabels = EnclosureLabels(),
  ): String? {
    val address = url.trim()
    if (address.isEmpty()) return null
    val kind = type?.lowercase(Locale.ROOT).orEmpty()
    val label =
      when {
        kind.startsWith("audio/") -> labels.audio
        kind.startsWith("video/") -> labels.video
        kind.startsWith("image/") -> labels.image
        else -> labels.other
      }
    return "<p><a href=\"${HtmlText.escapeHtml(address)}\">${HtmlText.escapeHtml(label)}</a></p>"
  }

  /** Turns plain web addresses in already-escaped text into links. */
  private fun linked(escaped: String): String {
    if (!escaped.contains("http")) return escaped
    return addressRegex.replace(escaped) { match ->
      var address = match.value
      var trailing = ""
      while (address.isNotEmpty() && address.last() in TRAILING_PUNCTUATION) {
        trailing = address.last() + trailing
        address = address.dropLast(1)
      }
      "<a href=\"$address\">$address</a>$trailing"
    }
  }
}

/** Recognises podcasts by the audio or video attachments their episodes carry. */
object PodcastFeeds {
  private val mediaExtensions =
    setOf("mp3", "m4a", "m4b", "aac", "ogg", "oga", "opus", "wav", "flac", "mp4", "m4v", "mov")

  /** Whether an entry's attachment is an episode: audio or video, by its type or its name. */
  fun isEpisode(url: String, type: String?): Boolean {
    val kind = type?.trim()?.lowercase(Locale.ROOT).orEmpty()
    if (kind.startsWith("audio/") || kind.startsWith("video/")) return true
    if (kind.isNotEmpty() && kind != "application/octet-stream") return false
    val path = url.trim().substringBefore('?').substringBefore('#')
    return path.substringAfterLast('.', "").lowercase(Locale.ROOT) in mediaExtensions
  }

  /** A feed is a podcast when at least half of its entries are episodes. */
  fun isPodcast(episodeCount: Int, entryCount: Int): Boolean =
    episodeCount > 0 && episodeCount * 2 >= entryCount
}

/** The link text for each kind of attachment. */
data class EnclosureLabels(
  val audio: String = "Play audio",
  val video: String = "Play video",
  val image: String = "Open image",
  val other: String = "Open attachment",
)
