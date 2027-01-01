struct Counter {
    private(set) var value = 0

    var label: String {
        Self.label(for: value)
    }

    static func label(for value: Int) -> String {
        value == 1 ? "1 tap" : "\(value) taps"
    }

    mutating func increment() {
        value += 1
    }

    mutating func reset() {
        value = 0
    }
}
