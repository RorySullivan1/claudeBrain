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

    @MainActor
    func testAStarIsStillThereAfterARelaunch() {
        let bird = "Terns \(UUID().uuidString.prefix(8))"
        let app = XCUIApplication()
        app.launchArguments = ["--in-memory"]
        app.launch()

        app.buttons["Tap me"].tap()
        app.buttons["Save count"].tap()
        let name = app.textFields["count-name"]
        XCTAssertTrue(name.waitForExistence(timeout: 10))
        name.tap()
        name.typeText(bird)
        app.buttons["Save"].tap()
        app.buttons["Saved counts"].tap()
        app.buttons["Star \(bird)"].tap()
        XCTAssertTrue(app.buttons["Remove star from \(bird)"].waitForExistence(timeout: 10))

        app.terminate()
        app.launch()
        app.buttons["Saved counts"].tap()
        let kept = app.buttons["Remove star from \(bird)"].waitForExistence(timeout: 10)

        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = "A star after a restart"
        screenshot.lifetime = .keepAlways
        add(screenshot)

        XCTAssertTrue(kept)
    }
}
