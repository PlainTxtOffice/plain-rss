package com.plaintxtoffice.plainrss

import com.plaintxtoffice.plainrss.domain.MediaEntryContent
import com.plaintxtoffice.plainrss.domain.ReaderInput
import com.plaintxtoffice.plainrss.domain.ReaderSanitizer
import com.plaintxtoffice.plainrss.domain.RssFeedParser
import com.plaintxtoffice.plainrss.domain.YouTubeAddress
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class MediaFeedsTest {
  private fun parse(xml: String) = RssFeedParser.parse(xml.toByteArray())

  // YouTube addresses

  @Test
  fun channelAddress_mapsToItsFeed() {
    val id = "UC" + "a".repeat(22)
    assertEquals(
      "https://www.youtube.com/feeds/videos.xml?channel_id=$id",
      YouTubeAddress.feedUrl("https://www.youtube.com/channel/$id"),
    )
    assertEquals(
      "https://www.youtube.com/feeds/videos.xml?channel_id=$id",
      YouTubeAddress.feedUrl("https://m.youtube.com/channel/$id/videos"),
    )
  }

  @Test
  fun playlistAddress_mapsToItsFeed() {
    assertEquals(
      "https://www.youtube.com/feeds/videos.xml?playlist_id=PL_abc-123",
      YouTubeAddress.feedUrl("https://www.youtube.com/playlist?list=PL_abc-123&si=x"),
    )
  }

  @Test
  fun otherAddresses_areLeftForDiscovery() {
    assertNull(YouTubeAddress.feedUrl("https://www.youtube.com/@Example"))
    assertNull(YouTubeAddress.feedUrl("https://www.youtube.com/channel/not-a-channel-id"))
    assertNull(YouTubeAddress.feedUrl("https://www.youtube.com/playlist?list=bad%20id"))
    assertNull(YouTubeAddress.feedUrl("https://example.com/channel/UC" + "a".repeat(22)))
    assertNull(YouTubeAddress.feedUrl("not an address"))
  }

  @Test
  fun videoLinks_areRecognised() {
    assertTrue(YouTubeAddress.isVideo("https://www.youtube.com/watch?v=abc"))
    assertTrue(YouTubeAddress.isVideo("https://www.youtube.com/shorts/abc"))
    assertTrue(YouTubeAddress.isVideo("https://youtu.be/abc"))
    assertFalse(YouTubeAddress.isVideo("https://youtu.be/"))
    assertFalse(YouTubeAddress.isVideo("https://www.youtube.com/@Example"))
    assertFalse(YouTubeAddress.isVideo("https://example.com/watch?v=abc"))
  }

  // Media RSS

  @Test
  fun videoEntry_takesItsContentFromTheMediaGroup() {
    val feed = parse(
      """
      <feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
        <title>Channel</title>
        <entry>
          <id>yt:video:abc</id>
          <title>A video</title>
          <link rel="alternate" href="https://www.youtube.com/watch?v=abc"/>
          <published>2026-11-20T10:00:00+00:00</published>
          <media:group>
            <media:title>A video</media:title>
            <media:thumbnail url="https://i.ytimg.com/vi/abc/hqdefault.jpg" width="480" height="360"/>
            <media:description>First line &lt;3
      second line, see https://example.com/page.

      Second paragraph.</media:description>
          </media:group>
        </entry>
      </feed>
      """.trimIndent(),
    )
    val article = feed.articles.single()
    assertEquals("A video", article.title)
    assertEquals("https://www.youtube.com/watch?v=abc", article.link)
    assertEquals(
      "First line <3 second line, see https://example.com/page. Second paragraph.",
      article.summary,
    )
    val html = article.contentHtml.orEmpty()
    assertTrue(
      html.startsWith(
        "<p><img src=\"https://i.ytimg.com/vi/abc/hqdefault.jpg\" alt=\"Video thumbnail\"></p>",
      ),
    )
    assertTrue(
      html.contains(
        "<p>First line &lt;3<br>second line, see <a href=\"https://example.com/page\">https://example.com/page</a>.</p>",
      ),
    )
    assertTrue(html.endsWith("<p>Second paragraph.</p>"))
  }

  @Test
  fun mediaThumbnail_doesNotReplaceAnEntrysOwnContent() {
    val feed = parse(
      """
      <rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel><title>Blog</title>
        <item><title>Post</title><description>Own text</description>
          <media:thumbnail url="https://example.com/t.jpg"/></item>
      </channel></rss>
      """.trimIndent(),
    )
    assertEquals("Own text", feed.articles.single().contentHtml)
  }

  // Attachments

  @Test
  fun podcastEnclosure_becomesAPlayLinkAtTheTop() {
    val feed = parse(
      """
      <rss version="2.0"><channel><title>Show</title>
        <item><title>Episode 1</title><link>https://example.com/ep1</link>
          <description>Notes</description>
          <enclosure url="https://cdn.example.com/ep1.mp3?a=1&amp;b=2" length="123" type="audio/mpeg"/></item>
      </channel></rss>
      """.trimIndent(),
    )
    val article = feed.articles.single()
    assertEquals("https://example.com/ep1", article.link)
    assertEquals(
      "<p><a href=\"https://cdn.example.com/ep1.mp3?a=1&amp;b=2\">Play audio</a></p>Notes",
      article.contentHtml,
    )
    // The reader turns it into a link that opens outside the app.
    val document = ReaderSanitizer.document(
      ReaderInput(title = "T", metadata = "", body = article.contentHtml.orEmpty()),
    )
    assertEquals(listOf("https://cdn.example.com/ep1.mp3?a=1&b=2"), document.links.values.toList())
  }

  @Test
  fun enclosureAlone_stillGivesAnEntryContent() {
    val feed = parse(
      """
      <rss version="2.0"><channel><title>Show</title>
        <item><title>Clip</title><enclosure url="https://cdn.example.com/clip.mp4" type="video/mp4"/></item>
      </channel></rss>
      """.trimIndent(),
    )
    assertEquals(
      "<p><a href=\"https://cdn.example.com/clip.mp4\">Play video</a></p>",
      feed.articles.single().contentHtml,
    )
  }

  @Test
  fun atomEnclosureLink_isNotTheArticleLink() {
    val feed = parse(
      """
      <feed xmlns="http://www.w3.org/2005/Atom"><title>Show</title>
        <entry><title>Episode</title><id>1</id>
          <link rel="enclosure" type="audio/mpeg" href="https://cdn.example.com/e.mp3"/>
          <link rel="alternate" href="https://example.com/episode"/>
          <content type="html">Notes</content></entry>
      </feed>
      """.trimIndent(),
    )
    val article = feed.articles.single()
    assertEquals("https://example.com/episode", article.link)
    assertTrue(
      article.contentHtml.orEmpty().startsWith(
        "<p><a href=\"https://cdn.example.com/e.mp3\">Play audio</a></p>",
      ),
    )
  }

  @Test
  fun enclosureLabels_followTheMediaType() {
    assertTrue(
      MediaEntryContent.enclosureHtml(
        "https://e.example/a.png",
        "image/png",
      ).orEmpty().contains("Open image"),
    )
    assertTrue(
      MediaEntryContent.enclosureHtml(
        "https://e.example/a.pdf",
        "application/pdf",
      ).orEmpty().contains("Open attachment"),
    )
    assertTrue(
      MediaEntryContent.enclosureHtml(
        "https://e.example/a",
        null,
      ).orEmpty().contains("Open attachment"),
    )
    assertNull(MediaEntryContent.enclosureHtml("   ", "audio/mpeg"))
  }
}
