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
        XCTAssertEqual(count.label, "1 tap")
    }
}
