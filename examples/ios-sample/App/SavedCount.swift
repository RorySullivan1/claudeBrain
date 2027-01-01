import Foundation
import SwiftData

@Model
final class SavedCount {
    var name: String = ""
    var value: Int = 0
    var createdAt: Date = Date.now

    init(name: String, value: Int, createdAt: Date = .now) {
        self.name = name
        self.value = value
        self.createdAt = createdAt
    }
}
