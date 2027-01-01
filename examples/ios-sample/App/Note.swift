import Foundation
import SwiftData

@Model
final class Note {
    var text: String = ""
    var createdAt: Date = Date.now

    init(text: String, createdAt: Date = .now) {
        self.text = text
        self.createdAt = createdAt
    }
}
