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

    @MainActor
    func testTenTapsShowTheMessage() {
        let app = XCUIApplication()
        app.launch()

        let count = app.staticTexts["count"]
        XCTAssertTrue(count.waitForExistence(timeout: 30))
        let message = app.staticTexts["message"]
        let button = app.buttons["Tap me"]

        for _ in 1...9 { button.tap() }
        XCTAssertEqual(count.label, "9 taps")
        XCTAssertFalse(message.exists)

        button.tap()
        let messageAppeared = message.waitForExistence(timeout: 10)

        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = "Counter after ten taps"
        screenshot.lifetime = .keepAlways
        add(screenshot)

        XCTAssertTrue(messageAppeared)
        XCTAssertEqual(message.label, "Nice, ten taps!")
        XCTAssertEqual(count.label, "10 taps")
    }
}
