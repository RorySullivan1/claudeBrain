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

@Test func messageAppearsAtTenTapsAndStays() {
    var counter = Counter()
    for _ in 1...9 { counter.increment() }
    #expect(counter.message == nil)
    counter.increment()
    #expect(counter.message == "Nice, ten taps!")
    counter.increment()
    #expect(counter.message == "Nice, ten taps!")
}
