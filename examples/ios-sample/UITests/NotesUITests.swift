import XCTest

final class NotesUITests: XCTestCase {
    @MainActor
    func testANoteIsStillThereAfterARelaunch() throws {
        let text = "Note \(UUID().uuidString.prefix(8))"
        let app = XCUIApplication()
        app.launch()
        app.buttons["Notes"].tap()
        app.buttons["Add note"].tap()

        let field = app.textFields["note-text"]
        XCTAssertTrue(field.waitForExistence(timeout: 10))
        field.tap()
        field.typeText(text)
        app.buttons["Save"].tap()
        XCTAssertTrue(app.staticTexts[text].waitForExistence(timeout: 10))

        app.terminate()
        app.launch()
        app.buttons["Notes"].tap()
        XCTAssertTrue(app.staticTexts[text].waitForExistence(timeout: 10))
    }
}
