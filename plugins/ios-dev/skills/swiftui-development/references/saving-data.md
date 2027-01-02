# Saving data with SwiftData

Needs iOS 17. The code here built and passed its tests on a Mac with Xcode 26.6 on 2027-01-01.

## Model

```swift
import Foundation
import SwiftData

@Model
final class Note {
    var text: String = ""
    var createdAt: Date = Date.now

    init(text: String, createdAt: Date = .now) {
        self.text = text
        self.createdAt = createdAt
    }
}
```

- Every stored property has a default value in its declaration, not only in `init`. See
  [Changing a model](#changing-a-model-later).
- Plain values, `Codable` structs and enums, and [other models can be
  stored](https://developer.apple.com/documentation/swiftdata/preserving-your-apps-model-data-across-launches).
- For a list of child records, say what deleting the parent does:
  `@Relationship(deleteRule: .cascade, inverse: \Item.list) var items: [Item] = []`. By default the children stay,
  with [no parent](https://developer.apple.com/documentation/swiftdata/preserving-your-apps-model-data-across-launches).
- iCloud sync, if it may come later, [rules out `@Attribute(.unique)` and required
  relationships](https://developer.apple.com/documentation/swiftdata/syncing-model-data-across-a-persons-devices).

## Store

Set it up once, on the app's scene. The argument gives UI tests an empty store that isn't written to disk:

```swift
WindowGroup {
    ContentView()
}
.modelContainer(for: Note.self, inMemory: CommandLine.arguments.contains("--in-memory"))
```

List each model type that isn't reachable through a relationship: `for: [Note.self, Tag.self]`. A preview of any
view that uses the store needs its own: `.modelContainer(for: Note.self, inMemory: true)`.

## Show

```swift
@Query(sort: \Note.createdAt, order: .reverse) private var notes: [Note]
```

`@Query` works only in a view and keeps itself up to date. Don't copy its result into `@State`. When a read
fails, the list is simply empty, so check
[`fetchError`](https://developer.apple.com/documentation/swiftdata/query/fetcherror) before you say that there is
nothing saved. Note the underscore:

```swift
.overlay {
    if _notes.fetchError != nil {
        ContentUnavailableView(
            "Couldn't load your notes",
            systemImage: "exclamationmark.triangle",
            description: Text("Close the app and open it again.")
        )
    } else if notes.isEmpty {
        ContentUnavailableView("No notes yet", systemImage: "note.text")
    }
}
```

## Add

The form edits a draft, so [Cancel has nothing to
undo](https://developer.apple.com/documentation/swiftdata/adding-and-editing-persistent-data-in-your-app). To
edit an existing record, copy its values into the draft in `.onAppear` and write them back on Save.

```swift
import SwiftData
import SwiftUI

struct NoteForm: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.modelContext) private var context
    @State private var text = ""
    @State private var saveFailed = false

    private var trimmed: String {
        text.trimmingCharacters(in: .whitespacesAndNewlines)
    }

    var body: some View {
        NavigationStack {
            Form {
                TextField("Note", text: $text)
                    .accessibilityIdentifier("note-text")
            }
            .navigationTitle("New note")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Save", action: save)
                        .disabled(trimmed.isEmpty)
                }
            }
            .alert("Your note wasn't saved", isPresented: $saveFailed) {
            } message: {
                Text("Try again. If it keeps happening, check that the phone has free space.")
            }
        }
    }

    private func save() {
        context.insert(Note(text: trimmed))
        do {
            try context.save()
            dismiss()
        } catch {
            context.rollback()
            saveFailed = true
        }
    }
}
```

`save()` is explicit because [autosave](https://developer.apple.com/documentation/swiftdata/modelcontext/autosaveenabled)
runs at a moment of its own and can't report a failure. `rollback()` [drops every unsaved
change](https://developer.apple.com/documentation/swiftdata/modelcontext/rollback()) in that context, not only
this one, so save each action as it happens.

## Delete

```swift
.onDelete { offsets in
    for index in offsets { context.delete(notes[index]) }
    do { try context.save() } catch { context.rollback(); deleteFailed = true }
}
```

`.onDelete` goes on a `ForEach` inside the `List`, not on the `List`.

## Test

A unit test uses a store in memory. Keep the container in a variable for the whole test:

```swift
import Foundation
import SwiftData
import Testing
@testable import SampleApp

@MainActor
@Test func aSavedNoteCanBeFetched() throws {
    let container = try ModelContainer(
        for: Note.self,
        configurations: ModelConfiguration(isStoredInMemoryOnly: true)
    )
    container.mainContext.insert(Note(text: "Ten taps"))
    try container.mainContext.save()

    let notes = try container.mainContext.fetch(FetchDescriptor<Note>())
    #expect(notes.map(\.text) == ["Ten taps"])
}
```

Only a relaunch proves that data reached the disk. This test uses the real store, so its text is unique:

```swift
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
```

Other UI tests set `app.launchArguments = ["--in-memory"]` before `app.launch()`.

## Changing a model later

Once the app is on someone's phone, its data has the old shape.

- **Adding a property:** give it a default value in its declaration, or make it optional. SwiftData then
  fills in the existing records by itself.
- **Adding one without either:** don't. Opening the old data threw an error or crashed in 4 of our 5 tries on
  iOS 26, with a number, text, a date and an enum. The app then breaks for people who already have it, while a
  clean simulator shows nothing wrong.

These rules come from tests, since Apple's pages don't spell them out for SwiftData. Before shipping a changed
model, test it: make a store with the old model at a temporary `ModelConfiguration(url:)`, then open it with the
new one.

To rename a property without losing its data, keep the old name:
[`@Attribute(originalName: "text") var body: String = ""`](https://developer.apple.com/documentation/swiftdata/preserving-your-apps-model-data-across-launches).
Splitting a property, changing its type or making one unique needs a
[`SchemaMigrationPlan`](https://developer.apple.com/documentation/swiftdata/schemamigrationplan); read its page
first, and test it with a store made by the old model.
