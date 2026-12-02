import Foundation
import Testing
@testable import Open_RSS

struct CollapsedFoldersTests {
    @Test func nothingIsCollapsedAtFirst() {
        let folders = CollapsedFolders(stored: "")
        #expect(folders.ids.isEmpty)
        #expect(folders.stored == "")
        #expect(!folders.contains(CollapsedFolders.unfiled))
    }

    @Test func togglingCollapsesThenExpands() {
        var folders = CollapsedFolders(stored: "")
        folders.toggle("news")
        folders.toggle(CollapsedFolders.unfiled)
        #expect(folders.contains("news"))
        #expect(folders.contains(CollapsedFolders.unfiled))
        folders.toggle("news")
        #expect(!folders.contains("news"))
        #expect(folders.stored == "unfiled")
    }

    @Test func storedTextRoundTripsInAStableOrder() {
        var folders = CollapsedFolders(stored: "")
        folders.toggle("b")
        folders.toggle("a")
        #expect(folders.stored == "a\nb")
        #expect(CollapsedFolders(stored: folders.stored) == folders)
        #expect(CollapsedFolders(stored: "b\n\na\nb\n").stored == "a\nb")
    }

    @Test func expandingOpensOnlyThatFolder() {
        var folders = CollapsedFolders(stored: "a\nunfiled")
        folders.expand(CollapsedFolders.unfiled)
        folders.expand("missing")
        #expect(folders.stored == "a")
    }
}
