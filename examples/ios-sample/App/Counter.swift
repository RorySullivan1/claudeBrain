struct Counter {
    private(set) var value = 0

    var label: String {
        value == 1 ? "1 tap" : "\(value) taps"
    }

    var message: String? {
        value >= 10 ? "Nice, ten taps!" : nil
    }

    mutating func increment() {
        value += 1
    }
}
