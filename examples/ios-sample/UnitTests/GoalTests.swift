import Testing
@testable import SampleApp

@Test func goalStatusCountsDownAndThenStaysReached() throws {
    let goal = try #require(Goal(target: 3))
    #expect(goal.status(for: 0) == "3 taps left")
    #expect(goal.status(for: 2) == "1 tap left")
    #expect(goal.status(for: 3) == "Goal reached!")
    #expect(goal.status(for: 4) == "Goal reached!")
}

@Test func onlyAWholeNumberAboveZeroIsAGoal() {
    #expect(Goal(text: " 25 ")?.target == 25)
    #expect(Goal(text: "") == nil)
    #expect(Goal(text: "0") == nil)
    #expect(Goal(text: "-4") == nil)
    #expect(Goal(text: "2.5") == nil)
    #expect(Goal(text: "ten") == nil)
    #expect(Goal(text: "99999999999999999999") == nil)
}
