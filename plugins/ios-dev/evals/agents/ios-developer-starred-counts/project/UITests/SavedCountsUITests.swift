import XCTest

final class SavedCountsUITests: XCTestCase {
    @MainActor
    func testASavedCountIsListed() {
        let app = XCUIApplication()
        app.launchArguments = ["--in-memory"]
        app.launch()

        app.buttons["Tap me"].tap()
        app.buttons["Save count"].tap()
        let name = app.textFields["count-name"]
        XCTAssertTrue(name.waitForExistence(timeout: 10))
        name.tap()
        name.typeText("Gulls")
        app.buttons["Save"].tap()
        app.buttons["Saved counts"].tap()
        let appeared = app.staticTexts["Gulls"].waitForExistence(timeout: 10)

        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = "Saved counts"
        screenshot.lifetime = .keepAlways
        add(screenshot)

        XCTAssertTrue(appeared)
    }
}
