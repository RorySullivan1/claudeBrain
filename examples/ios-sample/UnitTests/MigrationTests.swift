import Foundation
import SwiftData
import Testing

enum Old { @Model final class Entry { var text: String = ""; init(text: String) { self.text = text } } }
enum WithDefault { @Model final class Entry { var text: String = ""; var stars: Int = 3; init(text: String) { self.text = text } } }
enum WithOptional { @Model final class Entry { var text: String = ""; var stars: Int?; init(text: String) { self.text = text } } }
enum WithNeither { @Model final class Entry { var text: String = ""; var stars: Int; init(text: String, stars: Int) { self.text = text; self.stars = stars } } }
enum Renamed { @Model final class Entry { @Attribute(originalName: "text") var body: String = ""; init(body: String) { self.body = body } } }

@MainActor @Suite(.serialized) struct MigrationTests {
    let url = URL.temporaryDirectory.appending(path: "\(UUID().uuidString).store")

    init() throws {
        let container = try ModelContainer(for: Old.Entry.self, configurations: ModelConfiguration(url: url))
        container.mainContext.insert(Old.Entry(text: "kept"))
        try container.mainContext.save()
    }

    @Test func aDefaultFillsOldRecords() throws {
        let c = try ModelContainer(for: WithDefault.Entry.self, configurations: ModelConfiguration(url: url))
        let all = try c.mainContext.fetch(FetchDescriptor<WithDefault.Entry>())
        #expect(all.map(\.text) == ["kept"]); #expect(all.map(\.stars) == [3])
    }
    @Test func anOptionalFillsOldRecords() throws {
        let c = try ModelContainer(for: WithOptional.Entry.self, configurations: ModelConfiguration(url: url))
        let all = try c.mainContext.fetch(FetchDescriptor<WithOptional.Entry>())
        #expect(all.map(\.text) == ["kept"]); #expect(all.map(\.stars) == [nil])
    }
    @Test func neitherCannotOpenOldRecords() {
        #expect(throws: (any Error).self) {
            _ = try ModelContainer(for: WithNeither.Entry.self, configurations: ModelConfiguration(url: url))
        }
    }
    @Test func aRenameKeepsTheText() throws {
        let c = try ModelContainer(for: Renamed.Entry.self, configurations: ModelConfiguration(url: url))
        #expect(try c.mainContext.fetch(FetchDescriptor<Renamed.Entry>()).map(\.body) == ["kept"])
    }
}
