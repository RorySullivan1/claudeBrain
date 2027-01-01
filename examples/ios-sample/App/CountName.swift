import Foundation

enum CountName {
    /// The name as it will be saved, or nil when there is nothing to save.
    static func cleaned(_ text: String) -> String? {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        return trimmed.isEmpty ? nil : trimmed
    }
}
