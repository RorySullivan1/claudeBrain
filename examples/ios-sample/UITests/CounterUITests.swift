import XCTest

final class CounterUITests: XCTestCase {
    @MainActor
    func testTappingTheButtonUpdatesTheCount() {
        let app = XCUIApplication()
        app.launch()

        let count = app.staticTexts["count"]
        XCTAssertTrue(count.waitForExistence(timeout: 30))
        XCTAssertEqual(count.label, "0 taps")

        app.buttons["Tap me"].tap()

        // Kept even when the test passes, so every run returns a picture of the app.
        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = "Counter after one tap"
        screenshot.lifetime = .keepAlways
        add(screenshot)

        XCTAssertEqual(count.label, "1 tap")
    }
}
