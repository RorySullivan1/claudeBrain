import XCTest

final class AuditUITests: XCTestCase {
@MainActor
func testNotesAreAccessible() throws {
    let app = XCUIApplication()
    app.launchArguments = [
        "--in-memory",
        "-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXL",
    ]
    app.launch()
    app.buttons["Notes"].tap()
    XCTAssertTrue(app.staticTexts["No notes yet"].waitForExistence(timeout: 10))

    let screenshot = XCTAttachment(screenshot: app.screenshot())
    screenshot.name = "Notes with very large text"
    screenshot.lifetime = .keepAlways
    add(screenshot)

    try app.performAccessibilityAudit(for: [.sufficientElementDescription, .hitRegion, .trait])
}
@MainActor
func testTheFormIsAccessible() throws {
    let app = XCUIApplication()
    app.launchArguments = [
        "--in-memory",
        "-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXL",
    ]
    app.launch()
    app.buttons["Notes"].tap()
    XCTAssertTrue(app.staticTexts["No notes yet"].waitForExistence(timeout: 10))

    app.buttons["Add note"].tap()
    XCTAssertTrue(app.textFields["note-text"].waitForExistence(timeout: 10))
    let screenshot = XCTAttachment(screenshot: app.screenshot())
    screenshot.name = "Form with very large text"
    screenshot.lifetime = .keepAlways
    add(screenshot)

    try app.performAccessibilityAudit(for: [.sufficientElementDescription, .hitRegion, .trait])
}
}
