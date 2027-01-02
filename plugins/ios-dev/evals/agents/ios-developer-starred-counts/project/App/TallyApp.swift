import SwiftData
import SwiftUI

@main
struct TallyApp: App {
    var body: some Scene {
        WindowGroup {
            CounterView()
        }
        .modelContainer(for: SavedCount.self, inMemory: CommandLine.arguments.contains("--in-memory"))
    }
}
