import Testing
@testable import Tally

@Test func labelFollowsTheCount() {
    var counter = Counter()
    #expect(counter.label == "0 taps")
    counter.increment()
    #expect(counter.label == "1 tap")
    counter.increment()
    #expect(counter.label == "2 taps")
}

@Test func aBlankNameIsRefused() {
    #expect(CountName.cleaned("  \n") == nil)
}

@Test func aNameIsTrimmedAndShortened() {
    #expect(CountName.cleaned(" Gulls ") == "Gulls")
    #expect(CountName.cleaned(String(repeating: "a", count: 50))?.count == CountName.longest)
}
