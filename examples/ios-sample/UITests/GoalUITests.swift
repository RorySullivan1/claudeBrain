import XCTest

final class GoalUITests: XCTestCase {
    @MainActor
    func testReachingTheGoalSaysSo() {
        let app = XCUIApplication()
        app.launch()
        setGoal(2, in: app)

        let status = app.staticTexts["goal-status"]
        XCTAssertTrue(status.waitForExistence(timeout: 10))
        XCTAssertEqual(status.label, "2 taps left")

        app.buttons["Tap me"].tap()
        XCTAssertEqual(status.label, "1 tap left")
        keepScreenshot(of: app, named: "One tap left")

        app.buttons["Tap me"].tap()
        keepScreenshot(of: app, named: "Goal reached")
        XCTAssertEqual(status.label, "Goal reached!")
    }

    @MainActor
    func testTheGoalIsStillThereAfterARelaunch() {
        // The goal is really saved, so a new number each run stops an old one from passing this.
        let goal = Int.random(in: 20...99)
        let app = XCUIApplication()
        app.launch()
        setGoal(goal, in: app)
        XCTAssertTrue(app.staticTexts["\(goal) taps left"].waitForExistence(timeout: 10))

        app.terminate()
        app.launch()

        let status = app.staticTexts["\(goal) taps left"]
        let appeared = status.waitForExistence(timeout: 10)
        keepScreenshot(of: app, named: "Goal after closing and reopening")
        XCTAssertTrue(appeared)
    }

    @MainActor
    func testGoalScreensAreAccessibleWithLargeText() throws {
        let app = XCUIApplication()
        app.launchArguments = [
            "-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXL",
        ]
        app.launch()
        setGoal(1, in: app, screenshotName: "Goal form with very large text")

        app.buttons["Tap me"].tap()
        XCTAssertTrue(app.staticTexts["Goal reached!"].waitForExistence(timeout: 10))
        keepScreenshot(of: app, named: "Goal reached with very large text")
        try app.performAccessibilityAudit(for: [.sufficientElementDescription, .hitRegion, .trait])

        app.buttons["Change goal"].tap()
        XCTAssertTrue(app.textFields["goal-field"].waitForExistence(timeout: 10))
        try app.performAccessibilityAudit(for: [.sufficientElementDescription, .hitRegion, .trait])
    }

    /// Opens the goal form from the counter, types a number and saves it.
    @MainActor
    private func setGoal(_ goal: Int, in app: XCUIApplication, screenshotName: String? = nil) {
        let open = app.buttons.matching(NSPredicate(format: "label IN %@", ["Set goal", "Change goal"])).firstMatch
        XCTAssertTrue(open.waitForExistence(timeout: 30))
        open.tap()

        let field = app.textFields["goal-field"]
        XCTAssertTrue(field.waitForExistence(timeout: 10))
        field.tap()
        field.typeText("\(goal)")
        if let screenshotName {
            keepScreenshot(of: app, named: screenshotName)
        }
        app.buttons["Save"].tap()
        XCTAssertTrue(field.waitForNonExistence(timeout: 10))
    }

    @MainActor
    private func keepScreenshot(of app: XCUIApplication, named name: String) {
        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = name
        screenshot.lifetime = .keepAlways
        add(screenshot)
    }
}
