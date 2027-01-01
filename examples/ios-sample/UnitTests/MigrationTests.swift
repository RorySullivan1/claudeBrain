import Foundation
import SwiftData
import Testing

enum Mood: String, Codable { case good, bad }
enum Old { @Model final class Entry { var text: String = ""; init(text: String) { self.text = text } } }
enum AddInt { @Model final class Entry { var text: String = ""; var x: Int; init(x: Int) { self.x = x } } }
enum AddString { @Model final class Entry { var text: String = ""; var x: String; init(x: String) { self.x = x } } }
enum AddDate { @Model final class Entry { var text: String = ""; var x: Date; init(x: Date) { self.x = x } } }
enum AddEnum { @Model final class Entry { var text: String = ""; var x: Mood; init(x: Mood) { self.x = x } } }

/// Each test reports what happened as a recorded issue, so this run is meant to be red.
@MainActor @Suite(.serialized) struct MigrationTests {
    let url = URL.temporaryDirectory.appending(path: "\(UUID().uuidString).store")
    init() throws {
        let container = try ModelContainer(for: Old.Entry.self, configurations: ModelConfiguration(url: url))
        container.mainContext.insert(Old.Entry(text: "kept"))
        try container.mainContext.save()
    }
    func open<T: PersistentModel>(_ type: T.Type, _ read: (T) -> String) {
        do {
            let c = try ModelContainer(for: type, configurations: ModelConfiguration(url: url))
            do {
                let all = try c.mainContext.fetch(FetchDescriptor<T>())
                Issue.record("\(type): opened, \(all.count) records")
                for one in all { Issue.record("\(type): value \(read(one))") }
            } catch { Issue.record("\(type): opened, fetch threw \(error)") }
        } catch { Issue.record("\(type): open threw \(error)") }
    }
    @Test func addInt() { open(AddInt.Entry.self) { "\($0.x)" } }
    @Test func addString() { open(AddString.Entry.self) { "'\($0.x)'" } }
    @Test func addDate() { open(AddDate.Entry.self) { "\($0.x)" } }
    @Test func addEnum() { open(AddEnum.Entry.self) { "\($0.x)" } }
}
