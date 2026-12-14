import XCTest

/// Opening an article marks it read, on iPhone and in the iPad split view,
/// where the reader stays on screen while the selection changes.
///
/// Needs a Debug build: the app's `-plainRSSStoreSample` launch argument
/// shows invented sample feeds from an in-memory store, so no network is used
/// and the library on disk is never changed.
@MainActor
final class ReadStateUITests: XCTestCase {
    private let app = XCUIApplication()
    private let feed = "Harbor Dev Notes"
    private let first = "Shipping Smaller Updates, More Often"
    private let second = "A Practical Guide to Offline-First Apps"
    /// An unread sample article in another feed, which no step opens.
    private let untouched = "Finding the Winter Hexagon"
    private var isPad: Bool { UIDevice.current.userInterfaceIdiom == .pad }

    override func setUp() async throws {
        continueAfterFailure = false
    }

    func testOpeningArticlesMarksEachOneRead() throws {
        XCUIDevice.shared.orientation = .portrait
        // Marks the last automatic refresh as being in 2100, so launching does not refresh.
        app.launchArguments = ["-plainRSSStoreSample", "-lastAutoRefresh", "<real>4102444800</real>"]
        app.launch()

        openList(feed, showing: first)
        openArticle(first)
        openArticle(second)

        if !isPad { goBack() }
        openList("Unread", showing: untouched)
        let unreadList = app.collectionViews.containing(.staticText, identifier: untouched).firstMatch
        XCTAssertFalse(unreadList.staticTexts[first].exists, "The first article opened is still unread.")
        XCTAssertFalse(unreadList.staticTexts[second].exists, "The second article opened is still unread.")
    }

    // MARK: Helpers

    /// The feed list, which alone holds the "Unfiled" entry.
    private var feedList: XCUIElement {
        app.collectionViews.containing(.staticText, identifier: "Unfiled").firstMatch
    }

    /// Shows the feed list on iPad, where portrait can hide it.
    private func showSidebar() {
        let toggle = app.buttons["Show Sidebar"].firstMatch
        if toggle.waitForExistence(timeout: 2), toggle.isHittable {
            toggle.tap()
            sleep(1)
        }
    }

    private func openList(_ name: String, showing title: String) {
        let entry = feedList.staticTexts[name].firstMatch
        for _ in 0..<3 where !(entry.exists && entry.isHittable) {
            showSidebar()
        }
        entry.tap()
        // A tap made while the feed list and its bottom toolbar are still sliding back in can be missed.
        if !app.navigationBars[name].waitForExistence(timeout: 3) {
            entry.tap()
        }
        XCTAssertTrue(app.navigationBars[name].waitForExistence(timeout: 5))
        XCTAssertTrue(app.staticTexts[title].firstMatch.waitForExistence(timeout: 5))
    }

    /// Opens an article from the list on screen. On iPhone it then returns to
    /// the list; on iPad the list stays beside the reader.
    private func openArticle(_ title: String) {
        let row = app.staticTexts[title].firstMatch
        XCTAssertTrue(row.waitForExistence(timeout: 5))
        for _ in 0..<3 where !row.isHittable {
            // On iPad the feed list can cover the article list's left side;
            // tapping the article list beside it slides the feed list away.
            app.coordinate(withNormalizedOffset: .zero)
                .withOffset(CGVector(dx: feedList.frame.maxX + 20, dy: row.frame.midY))
                .tap()
            sleep(1)
        }
        row.tap()
        sleep(2)
        if !isPad { goBack() }
    }

    private func goBack() {
        app.navigationBars.buttons.element(boundBy: 0).tap()
        sleep(1)
    }
}
