import Testing
@testable import SampleApp

@Test func labelFollowsTheCount() {
    var counter = Counter()
    #expect(counter.label == "0 taps")
    counter.increment()
    #expect(counter.label == "1 tap")
    counter.increment()
    #expect(counter.label == "2 taps")
}
