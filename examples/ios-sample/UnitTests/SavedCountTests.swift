import Foundation
import SwiftData
import Testing
@testable import SampleApp

@MainActor
@Test func aSavedCountCanBeFetched() throws {
    let container = try ModelContainer(
        for: SavedCount.self,
        configurations: ModelConfiguration(isStoredInMemoryOnly: true)
    )
    container.mainContext.insert(SavedCount(name: "Press-ups", value: 12))
    try container.mainContext.save()

    let saved = try container.mainContext.fetch(FetchDescriptor<SavedCount>())
    #expect(saved.map(\.name) == ["Press-ups"])
    #expect(saved.map(\.value) == [12])
}
