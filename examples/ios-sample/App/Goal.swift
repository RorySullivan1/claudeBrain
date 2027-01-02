/// A number of taps to reach. A goal is at least one tap.
struct Goal {
    let target: Int

    init?(target: Int) {
        guard target > 0 else { return nil }
        self.target = target
    }

    /// Reads what was typed into the goal field.
    init?(text: String) {
        guard let number = Int(text.filter { !$0.isWhitespace }) else { return nil }
        self.init(target: number)
    }

    func isReached(by count: Int) -> Bool {
        count >= target
    }

    func status(for count: Int) -> String {
        if isReached(by: count) {
            return "Goal reached!"
        }
        let left = target - count
        return left == 1 ? "1 tap left" : "\(left) taps left"
    }
}
