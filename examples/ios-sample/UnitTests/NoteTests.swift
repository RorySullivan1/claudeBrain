import Foundation
import SwiftData
import Testing
@testable import SampleApp

@MainActor
@Test func aSavedNoteCanBeFetched() throws {
    let container = try ModelContainer(
        for: Note.self,
        configurations: ModelConfiguration(isStoredInMemoryOnly: true)
    )
    container.mainContext.insert(Note(text: "Ten taps"))
    try container.mainContext.save()

    let notes = try container.mainContext.fetch(FetchDescriptor<Note>())
    #expect(notes.map(\.text) == ["Ten taps"])
}
