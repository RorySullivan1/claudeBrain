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

@Test func resetStartsTheCountAgain() {
    var counter = Counter()
    counter.increment()
    counter.reset()
    #expect(counter.value == 0)
}

@Test func aCountNameIsTrimmedAndCannotBeBlank() {
    #expect(CountName.cleaned("  Press-ups \n") == "Press-ups")
    #expect(CountName.cleaned("   ") == nil)
}
