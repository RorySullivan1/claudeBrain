import Testing
@testable import Tally

@Test func starredComeFirstAndKeepTheirOrder() {
    let counts = [("Gulls", false), ("Terns", true), ("Ducks", false), ("Swans", true)]
    #expect(starredFirst(counts, isStarred: \.1).map(\.0) == ["Terns", "Swans", "Gulls", "Ducks"])
}
