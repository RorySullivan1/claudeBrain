import Foundation
import SwiftData

@Model
final class SavedCount {
    var name: String = ""
    var value: Int = 0
    var savedAt: Date = Date.now
    var isStarred: Bool

    init(name: String, value: Int, savedAt: Date = .now) {
        self.name = name
        self.value = value
        self.savedAt = savedAt
        self.isStarred = false
    }
}
