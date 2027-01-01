import SwiftData
import SwiftUI

@main
struct SampleApp: App {
    var body: some Scene {
WindowGroup {
    ContentView()
}
.modelContainer(for: Note.self, inMemory: CommandLine.arguments.contains("--in-memory"))
    }
}
