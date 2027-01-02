import Foundation

/// The rules for the name of a saved count.
enum CountName {
    static let longest = 40

    /// The name to store, or nil if there is nothing to store.
    static func cleaned(_ typed: String) -> String? {
        let name = typed.trimmingCharacters(in: .whitespacesAndNewlines)
        return name.isEmpty ? nil : String(name.prefix(longest))
    }
}
