import XCTest

final class SavedCountsUITests: XCTestCase {
    @MainActor
    func testASavedCountIsStillThereAfterARelaunch() {
        // The real store, which outlives the test, so the name is unique.
        let name = "Press-ups \(UUID().uuidString.prefix(8))"
        let app = XCUIApplication()
        app.launch()

        let tap = app.buttons["Tap me"]
        XCTAssertTrue(tap.waitForExistence(timeout: 30))
        tap.tap()
        tap.tap()
        app.buttons["Save count"].tap()

        let field = app.textFields["count-name"]
        XCTAssertTrue(field.waitForExistence(timeout: 10))
        field.tap()
        field.typeText(name)
        app.buttons["Save"].tap()

        // Saving starts the next count from zero.
        let zero = NSPredicate(format: "identifier == 'count' AND label == '0 taps'")
        XCTAssertTrue(app.staticTexts.matching(zero).firstMatch.waitForExistence(timeout: 10))

        app.terminate()
        app.launch()
        app.buttons["Saved counts"].tap()

        let row = app.staticTexts[name]
        let appeared = row.waitForExistence(timeout: 10)
        keepScreenshot(of: app, named: "Saved counts after a relaunch")
        XCTAssertTrue(appeared)
        let detail = app.staticTexts.matching(NSPredicate(format: "label BEGINSWITH %@", "2 taps, ")).firstMatch
        XCTAssertTrue(detail.exists)
    }

    @MainActor
    func testTheNewScreensPassTheAccessibilityAudit() throws {
        let app = XCUIApplication()
        app.launchArguments = [
            "--in-memory",
            "-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXL",
        ]
        app.launch()

        let savedCounts = app.buttons["Saved counts"]
        XCTAssertTrue(savedCounts.waitForExistence(timeout: 30))
        savedCounts.tap()
        let empty = app.staticTexts["No saved counts"]
        let showedEmpty = empty.waitForExistence(timeout: 10)
        keepScreenshot(of: app, named: "No saved counts")
        XCTAssertTrue(showedEmpty)
        try app.performAccessibilityAudit(for: [.sufficientElementDescription, .hitRegion, .trait])

        app.navigationBars.buttons.element(boundBy: 0).tap()
        app.buttons["Tap me"].tap()
        app.buttons["Save count"].tap()

        let field = app.textFields["count-name"]
        XCTAssertTrue(field.waitForExistence(timeout: 10))
        field.tap()
        field.typeText("Press-ups")
        keepScreenshot(of: app, named: "Naming a count")
        try app.performAccessibilityAudit(for: [.sufficientElementDescription, .hitRegion, .trait])
    }

    @MainActor
    private func keepScreenshot(of app: XCUIApplication, named name: String) {
        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = name
        screenshot.lifetime = .keepAlways
        add(screenshot)
    }
}
