package com.plaintxtoffice.plainrss

import com.plaintxtoffice.plainrss.domain.FeedDiscovery
import com.plaintxtoffice.plainrss.domain.ReaderInput
import com.plaintxtoffice.plainrss.domain.ReaderLibrary
import com.plaintxtoffice.plainrss.domain.ReaderSanitizer
import com.plaintxtoffice.plainrss.domain.ReaderUrl
import com.plaintxtoffice.plainrss.domain.RssDateParser
import com.plaintxtoffice.plainrss.domain.RssFeedParser
import com.plaintxtoffice.plainrss.model.Article
import com.plaintxtoffice.plainrss.model.ParsedArticle
import com.plaintxtoffice.plainrss.model.RssParserException
import java.time.Instant
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

class FeedEdgeCaseTest {
  private fun parse(xml: String) = RssFeedParser.parse(xml.toByteArray())

  private fun millis(iso: String): Long = Instant.parse(iso).toEpochMilli()

  // Parser

  @Test
  fun atomSource_doesNotReplaceTheEntrysOwnFields() {
    val feed = parse(
      """
      <feed xmlns="http://www.w3.org/2005/Atom"><title>Planet</title>
        <entry><title>First post</title><id>entry-1</id>
          <link href="https://example.com/first"/>
          <published>2024-01-01T00:00:00Z</published>
          <author><name>Ann</name><uri>https://example.com/ann</uri></author>
          <source><title>Ann's Blog</title><id>blog-a</id>
            <link href="https://example.com/blog"/><updated>2020-01-01T00:00:00Z</updated></source>
        </entry>
        <entry><title>Second post</title><id>entry-2</id>
          <source><title>Ann's Blog</title><id>blog-a</id></source>
        </entry>
      </feed>
      """.trimIndent(),
    )
    assertEquals("Planet", feed.title)
    assertEquals(listOf("First post", "Second post"), feed.articles.map { it.title })
    assertEquals(listOf("entry-1", "entry-2"), feed.articles.map { it.guid })
    assertEquals("https://example.com/first", feed.articles[0].link)
    assertEquals(millis("2024-01-01T00:00:00Z"), feed.articles[0].publishedAt)
    assertNull(feed.articles[1].publishedAt)
  }

  @Test
  fun rssSourceAndAuthor_leaveTheItemAlone() {
    val feed = parse(
      """
      <rss version="2.0"><channel><title>Feed</title>
        <item><title>Item</title><guid>g1</guid><link>https://example.com/item</link>
          <author>ann@example.com (Ann)</author>
          <source url="https://example.com/other.xml">Other Feed</source>
          <description>Body</description></item>
      </channel></rss>
      """.trimIndent(),
    )
    assertEquals(1, feed.articles.size)
    assertEquals("Item", feed.articles[0].title)
    assertEquals("g1", feed.articles[0].guid)
    assertEquals("https://example.com/item", feed.articles[0].link)
    assertEquals("Body", feed.articles[0].summary)
  }

  @Test
  fun atomXhtmlContent_keepsItsBody() {
    val feed = parse(
      """
      <feed xmlns="http://www.w3.org/2005/Atom"><title>F</title>
        <entry><id>1</id>
          <title type="xhtml"><div xmlns="http://www.w3.org/1999/xhtml">A <em>bold</em> title</div></title>
          <content type="xhtml"><div xmlns="http://www.w3.org/1999/xhtml">
            <p>Fish &amp; chips, 1 &lt; 2.<br/>See <a href="https://example.com/a?x=1&amp;y=2">the page</a>.</p>
          </div></content>
        </entry>
        <entry><id>2</id><title>Prefixed</title>
          <content type="xhtml" xmlns:x="http://www.w3.org/1999/xhtml"><x:div><x:p>Second body</x:p></x:div></content>
        </entry>
      </feed>
      """.trimIndent(),
    )
    val first = feed.articles[0]
    assertEquals("A bold title", first.title)
    assertEquals("Fish & chips, 1 < 2. See the page.", first.summary)
    val html = first.contentHtml.orEmpty()
    assertTrue(html.startsWith("<div>"))
    assertTrue(html.endsWith("</div>"))
    assertTrue(html.contains("<p>Fish &amp; chips, 1 &lt; 2.<br>See "))
    assertTrue(html.contains("<a href=\"https://example.com/a?x=1&amp;y=2\">the page</a>."))
    assertFalse(html.contains("xmlns"))
    assertFalse(html.contains("</br>"))
    assertEquals("Prefixed", feed.articles[1].title)
    assertEquals("<div><p>Second body</p></div>", feed.articles[1].contentHtml)
  }

  @Test
  fun htmlTypedContent_isUnchanged() {
    val feed = parse(
      """
      <feed xmlns="http://www.w3.org/2005/Atom"><title>F</title>
        <entry><id>1</id><title type="html">Tom &amp;amp; Jerry</title>
          <content type="html">&lt;p&gt;Escaped body&lt;/p&gt;</content></entry>
      </feed>
      """.trimIndent(),
    )
    assertEquals("Tom & Jerry", feed.articles[0].title)
    assertEquals("<p>Escaped body</p>", feed.articles[0].contentHtml)
  }

  @Test
  fun blankLinesBeforeTheDeclaration_areAccepted() {
    val xml = "\n\n  <?xml version=\"1.0\" encoding=\"UTF-8\"?>\n" +
      "<rss version=\"2.0\"><channel><title>Feed</title><item><title>Item</title></item></channel></rss>"
    val feed = parse(xml)
    assertEquals("Feed", feed.title)
    assertEquals(1, feed.articles.size)
  }

  @Test
  fun brokenFeed_givesAReadableError() {
    val error = assertThrows(RssParserException::class.java) {
      parse("<rss><channel><title>Feed</title><item><title>Unclosed</channel></rss>")
    }
    assertEquals("The feed could not be parsed.", error.message)
  }

  @Test
  fun dates_acceptShortIsoFormsAndAWrongDayName() {
    val midnight = millis("2026-11-30T00:00:00Z")
    val quarterPast = millis("2026-11-30T10:15:00Z")
    assertEquals(midnight, RssDateParser.parse("2026-11-30"))
    assertEquals(quarterPast, RssDateParser.parse("2026-11-30T10:15Z"))
    assertEquals(quarterPast, RssDateParser.parse("2026-11-30T10:15:00"))
    assertEquals(quarterPast, RssDateParser.parse("2026-11-30T12:15+02:00"))
    // 30 November 2026 is a Monday.
    assertEquals(quarterPast, RssDateParser.parse("Mon, 30 Nov 2026 10:15:00 GMT"))
    assertEquals(quarterPast, RssDateParser.parse("Fri, 30 Nov 2026 10:15:00 GMT"))
    assertNull(RssDateParser.parse("yesterday"))
  }

  // Discovery

  @Test
  fun discovery_readsUnquotedAttributesAndLateLinks() {
    val unquoted =
      "<html><head><link rel=alternate type=application/rss+xml href=/feed.xml></head></html>"
    assertEquals(
      "https://example.com/feed.xml",
      FeedDiscovery.feedUrl(unquoted.toByteArray(), "https://example.com/blog/"),
    )
    val late = "<html><head>" + " ".repeat(900_000) +
      "<link rel=\"alternate\" type=\"application/atom+xml\" href=\"https://example.com/late.xml\"></head></html>"
    assertEquals(
      "https://example.com/late.xml",
      FeedDiscovery.feedUrl(late.toByteArray(), "https://example.com/"),
    )
  }

  // Addresses

  @Test
  fun feedAddresses_areStoredAsHttps() {
    assertEquals("https://example.com/feed.xml", ReaderUrl.feedAddress("  example.com/feed.xml "))
    assertEquals("https://example.com/Feed", ReaderUrl.feedAddress("http://Example.COM/Feed"))
    assertEquals("https://example.com/a", ReaderUrl.feedAddress("http://example.com:80/a"))
    assertEquals(
      "https://example.com:8443/a?b=C",
      ReaderUrl.feedAddress("https://example.com:8443/a?b=C"),
    )
    assertEquals("https://203.0.113.7/feed", ReaderUrl.feedAddress("http://203.0.113.7/feed"))
    assertNull(ReaderUrl.feedAddress("ftp://example.com/feed"))
    assertNull(ReaderUrl.feedAddress("https:///feed"))
    assertNull(ReaderUrl.feedAddress("   "))
  }

  @Test
  fun plainHttp_isNeverLoadable() {
    assertTrue(ReaderUrl.isSecure("https://example.com/a"))
    assertFalse(ReaderUrl.isSecure("http://example.com/a"))
    assertFalse(ReaderUrl.isSecure("http://192.168.1.20/a"))
    assertEquals("https://example.com/a", ReaderUrl.secured("http://example.com/a"))
    assertEquals("https://example.com/a", ReaderUrl.secured("https://example.com/a"))
  }

  // Reader

  private fun html(body: String, allowsImages: Boolean = false) = ReaderSanitizer.document(
    ReaderInput(title = "T", metadata = "", body = body, allowsImages = allowsImages),
  )

  @Test
  fun reader_loadsHttpImagesOverHttps() {
    val document = html("<img src=\"http://example.com/a.png\" alt=\"A\">", allowsImages = true)
    assertEquals(listOf("https://example.com/a.png"), document.images.values.toList())
  }

  @Test
  fun selfClosingBlockedTag_doesNotHideTheRest() {
    val page = html(
      "<p>Before</p><iframe src=\"https://example.com/x\" /><video/><p>After</p>",
    ).html
    assertTrue(page.contains("<p>Before</p>"))
    assertTrue(page.contains("<p>After</p>"))
    // A script's source stays hidden even when its opening tag is written as self-closing.
    val script = html("<script src=\"x.js\" />var hidden = 1;</script><p>Shown</p>").html
    assertFalse(script.contains("hidden"))
    assertTrue(script.contains("<p>Shown</p>"))
    // An element that is opened and closed normally still hides its content.
    val frame = html("<iframe>inside</iframe><p>Shown</p>").html
    assertFalse(frame.contains("inside"))
    assertTrue(frame.contains("<p>Shown</p>"))
  }

  // Retention

  @Test
  fun newUndatedArticle_survivesRetention() {
    val feedUrl = "https://fixture.invalid/undated"
    val stored = (0 until 5).map { ParsedArticle(title = "Old $it", guid = "b$it") }
    var articles: List<Article> =
      ReaderLibrary.mergeArticles(stored, emptyList(), feedUrl, nowMillis = 1_000L)
    articles = ReaderLibrary.trimFeedArticles(articles, feedUrl, limit = 5)
    assertEquals(5, articles.size)

    // The publisher adds an article at the top whose GUID sorts after every stored one.
    val listing = listOf(ParsedArticle(title = "New", guid = "z9")) + stored
    for (round in 1..3) {
      articles =
        ReaderLibrary.mergeArticles(
          listing,
          articles,
          feedUrl,
          nowMillis = 1_000L + round * 60_000L,
        )
      articles = ReaderLibrary.trimFeedArticles(articles, feedUrl, limit = 5)
      assertEquals(setOf("z9", "b0", "b1", "b2", "b3"), articles.map { it.guid }.toSet())
    }
    assertEquals("z9", ReaderLibrary.sortArticles(articles).first().guid)
  }

  @Test
  fun undatedFeedLongerThanTheLimit_keepsTheSameArticles() {
    val feedUrl = "https://fixture.invalid/long"
    val listing = (0 until 10).map { ParsedArticle(title = "Undated", guid = "$it") }
    var articles: List<Article> = emptyList()
    for (round in 1..3) {
      articles =
        ReaderLibrary.mergeArticles(listing, articles, feedUrl, nowMillis = round * 60_000L)
      articles = ReaderLibrary.trimFeedArticles(articles, feedUrl, limit = 3)
      assertEquals(setOf("0", "1", "2"), articles.map { it.guid }.toSet())
    }
  }

  // Refresh messages

  @Test
  fun refreshFailures_areSummarised() {
    val failures = (1..7).map { "Feed $it: offline" }
    assertEquals(
      "Feed 1: offline\nFeed 2: offline",
      ReaderLibrary.refreshFailureText(failures.take(2)),
    )
    assertTrue(
      ReaderLibrary.refreshFailureText(
        failures.take(6),
      ).endsWith("Feed 5: offline\n…and 1 more feed."),
    )
    val text = ReaderLibrary.refreshFailureText(failures)
    assertTrue(text.endsWith("…and 2 more feeds."))
    assertFalse(text.contains("Feed 6"))
  }
}
