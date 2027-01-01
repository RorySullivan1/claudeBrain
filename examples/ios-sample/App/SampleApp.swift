import SwiftData
import SwiftUI

@main
struct SampleApp: App {
    var body: some Scene {
        WindowGroup {
            CounterView()
        }
        .modelContainer(for: SavedCount.self, inMemory: CommandLine.arguments.contains("--in-memory"))
    }
}
