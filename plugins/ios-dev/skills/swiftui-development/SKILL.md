---
name: swiftui-development
description: >-
  Load before writing or changing Swift or SwiftUI code in an iPhone app, even one small screen:
  navigation, state, saved data, networking, errors, accessibility, tests. Use on "add a settings
  page", "it forgets my list".
---

# SwiftUI development

**Routes to:** `ios-cloud-build`, `ios-app-planning`

Write native iPhone code that compiles the first time, keeps the user's data, and can be changed next year.
You often can't compile SwiftUI where you are, so prefer the plain, documented way to do a thing over the
clever one. The Mac build and its screenshots, through `ios-cloud-build`, are the proof.

**Assumes iOS 17 or later.** That is the first version with
[Observation](https://developer.apple.com/documentation/swiftui/managing-model-data-in-your-app) and
[SwiftData](https://developer.apple.com/documentation/swiftdata), which everything here builds on. Anything
newer is marked with its version.

## Principles

- **Follow the app you are in.** Match its structure, names and settings. Don't modernise code that the task
  doesn't touch.
- **Use the standard parts.** `List`, `Form`, `NavigationStack` and `.toolbar` bring text sizing, dark mode,
  VoiceOver and [the current iOS look](https://developer.apple.com/documentation/technologyoverviews/adopting-liquid-glass)
  for free. Hand-drawn bars and buttons lose all four.
- **One owner for each piece of data.** Everything else reads it or is lent a binding to it.
- **Logic lives outside views.** Sums, rules and parsing go in plain Swift files with no SwiftUI import,
  where a test can reach them and Linux can check them. Keep their tests in a file of their own too: a test
  file that imports SwiftData is left to the Mac whole.
- **Every screen has more than one state.** Decide what it shows when empty, loading and failed before you
  write the full one.

## Before you write

1. **Read the project definition** (`project.yml`, or the build settings in the `.xcodeproj`) for three
   things: the lowest iOS version (`deploymentTarget`), the Swift version, and
   `SWIFT_DEFAULT_ACTOR_ISOLATION`. Read `.xcode-version` too.
2. **Read a neighbouring screen and its test**, and copy their conventions.
3. **Look up what you aren't sure of.** SwiftUI changes every year and your memory mixes the years. Apple's
   pages are readable as text if you add `.md`:
   `curl -sL https://developer.apple.com/documentation/swiftui/navigationstack.md`. The top lists the iOS
   versions: `"iOS: 18.0.0 -"` means 18 and later, and an end version means it is deprecated. An address that
   holds brackets needs quotes. [SwiftUI updates](https://developer.apple.com/documentation/updates/swiftui)
   lists what is new.
4. **If the app targets less than iOS 17**, keep its own patterns (`ObservableObject`, Core Data). Raising
   the target drops users, so that is the user's decision.

For a new app, suggest iOS 18 as the lowest version: [Apple counted](https://developer.apple.com/support/app-store/)
79% of iPhones on iOS 26 and 14% on iOS 18 in June 2026. The Mac build tests only the newest simulator it has,
so say that older versions compile but weren't run.

## Which API now

Old examples outnumber new ones, so check your first instinct against this table. Everything on the left is
deprecated, except `ObservableObject`, which Apple keeps for older apps.

| Don't write | Write | From |
|---|---|---|
| [`NavigationView`](https://developer.apple.com/documentation/swiftui/navigationview) | [`NavigationStack`](https://developer.apple.com/documentation/swiftui/navigationstack) | iOS 16 |
| [`.tabItem`](https://developer.apple.com/documentation/swiftui/view/tabitem(_:)) | [`Tab("Notes", systemImage: "note.text") { … }`](https://developer.apple.com/documentation/swiftui/tab); keep `.tabItem` if the app supports iOS 17 | iOS 18 |
| `ObservableObject`, `@Published`, `@StateObject` | [`@Observable` with `@State`](https://developer.apple.com/documentation/swiftui/migrating-from-the-observable-object-protocol-to-the-observable-macro) | iOS 17 |
| [`.onChange(of:) { new in }`](https://developer.apple.com/documentation/swiftui/view/onchange(of:perform:)) | `.onChange(of: value) { old, new in }` | iOS 17 |
| [`.foregroundColor`](https://developer.apple.com/documentation/swiftui/view/foregroundcolor(_:)) | [`.foregroundStyle`](https://developer.apple.com/documentation/swiftui/view/foregroundstyle(_:)) | iOS 15 |
| [`.cornerRadius(12)`](https://developer.apple.com/documentation/swiftui/view/cornerradius(_:antialiased:)) | `.clipShape(.rect(cornerRadius: 12))` | iOS 16 |
| [`.navigationBarItems`](https://developer.apple.com/documentation/swiftui/view/navigationbaritems(trailing:)) | `.toolbar { ToolbarItem { … } }` | iOS 14 |
| [`.alert(isPresented:) { Alert(…) }`](https://developer.apple.com/documentation/swiftui/view/alert(ispresented:content:)) | [`.alert("Title", isPresented:) { buttons } message: { … }`](https://developer.apple.com/documentation/swiftui/view/alert(_:ispresented:actions:message:)) | iOS 15 |
| [`UIScreen.main`](https://developer.apple.com/documentation/uikit/uiscreen/main) for sizes | Let stacks and lists size themselves | |

To use something newer than the app's lowest version, wrap it in `if #available(iOS 26, *)` with a working
`else`, or leave it out. Leaving it out is usually right for a small app.

## State: who owns it

| The data is… | Hold it in |
|---|---|
| Used by one view, such as a text field or "is the sheet open" | `@State private var` |
| Owned by a parent, changed by this view | `@Binding var` |
| A class with logic that several views share | `@Observable` class, created once in `@State`, then passed down, or shared with `.environment(model)` |
| Such an object, and this view needs `$model.name` for a field | [`@Bindable var model`](https://developer.apple.com/documentation/swiftui/bindable) |
| Saved records | SwiftData `@Query`; see [Saving data](#saving-data) |
| A small setting, such as sort order | [`@AppStorage("sortOrder")`](https://developer.apple.com/documentation/swiftui/appstorage) |
| Worked out from other data | A computed property. Never a second copy |

- Write `@MainActor @Observable final class` for a class that a screen reads. It is right whichever
  concurrency setting the project uses.
- Don't copy a value passed into a view into `@State` to display it: the copy doesn't follow later changes.
  An edit form is the exception, since a draft is meant to be separate.
- [Before Xcode 27](https://developer.apple.com/documentation/swiftui/state), the object in
  `@State private var model = Model()` is created again each time the view is. Keep its `init` free of work
  and load in `.task`.

## Screens and navigation

- One `NavigationStack` for each tab or sheet, at its root. A screen that is pushed doesn't add its own.
- Link by value, and say once where each type goes. Put the destination on the `List`, [not inside
  it](https://developer.apple.com/documentation/swiftui/view/navigationdestination(for:destination:)), where
  it can be missed:

  ```swift
  NavigationStack {
      List(notes) { note in
          NavigationLink(note.text, value: note)
      }
      .navigationTitle("Notes")
      .navigationDestination(for: Note.self) { note in
          NoteDetail(note: note)
      }
  }
  ```

- For one fixed place with no list, `NavigationLink("Saved counts") { SavedCountsView() }` is enough.
- **Push** to go deeper into something. Use a **sheet** for a short task with Cancel and Save. Use **tabs** for
  two to five places of equal weight, not for actions.
- A sheet closes itself with `@Environment(\.dismiss) private var dismiss`. To open one for a chosen item,
  use `.sheet(item:)`, so that the item can't be missing.
- Split a view when `body` stops fitting on a page, into small `View` structs in their own files.

## Saving data

**Read `${CLAUDE_PLUGIN_ROOT}/skills/swiftui-development/references/saving-data.md` before you write or change
anything that is saved.** It holds a tested model, form and relaunch test. The rules it explains:

- Records go in SwiftData. Small settings go in `@AppStorage`. Passwords and tokens go in the
  [Keychain](https://developer.apple.com/documentation/security/keychain-services), never in the other two.
- Call `try context.save()` when the user presses Save, and show an alert if it throws. Autosave picks its own
  moment and has nobody to tell when it fails.
- Give every new property on a model that has shipped a default value in its declaration. Without one, the
  app may fail to open the data already on people's phones.

## Networking

**Read `${CLAUDE_PLUGIN_ROOT}/skills/swiftui-development/references/networking.md` before you write a
request.** It holds a tested client, screen and unit tests. The rules:

- `URLSession` with `async`/`await` and `Decodable` is enough. Don't add a package for it.
- A 404 or 500 doesn't throw. [Check the status
  code](https://developer.apple.com/documentation/foundation/fetching-website-data-into-memory) yourself.
- Start loading in `.task`, which [cancels when the view
  goes](https://developer.apple.com/documentation/swiftui/view/task(name:priority:file:line:_:)). A
  cancelled request isn't an error to show.
- Use HTTPS. [iOS blocks plain HTTP](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity)
  by default; don't switch that off to make a request work.
- Anything inside an app can be read by someone determined, so a secret API key can't ship in one. Say so if
  the feature needs one: it needs a server.

## Errors

- Say what happened and what to do next, in the user's words: "Your note wasn't saved. Try again." Never
  show `error.localizedDescription` on its own.
- **A screen that can't show its content** uses
  [`ContentUnavailableView`](https://developer.apple.com/documentation/swiftui/contentunavailableview) with a
  way to retry. **An action that failed** uses an alert, and keeps what the user typed.
- No `try!`, no `!` on data from outside, and no `try?` that hides a failure the user should know about.
  `catch { print(error) }` is hiding it too.
- Confirm before deleting something that can't be brought back, unless it is a swipe on one row.

## Accessibility

Standard controls [come with most of it](https://developer.apple.com/documentation/swiftui/accessibility-fundamentals).
What is left to you:

- **Text sizes:** use styles such as `.font(.headline)`, not `.font(.system(size: 17))`, so text grows with
  the user's setting. Don't give text a fixed height. Put long content in a `List`, `Form` or `ScrollView`.
- **Names:** a button that shows only an icon needs a spoken name. `Button("Add note", systemImage: "plus")`
  has one. A picture needs `.accessibilityLabel("…")`, or `.accessibilityHidden(true)` if it is decoration.
- **Touch size:** at least [44 by 44
  points](https://developer.apple.com/design/human-interface-guidelines/buttons) for anything tapped. Use
  `.controlSize(.large)` on a main button that stands alone.
- **Colour:** use `.primary`, `.secondary` and `.tint`, which adapt to dark mode. Never let colour alone carry
  the meaning.
- `.accessibilityIdentifier` is for tests. It gives a VoiceOver user nothing.

Check each screen you add or visibly change, sheets included, in a UI test:

- **Names and sizes:** Apple's [accessibility
  audit](https://developer.apple.com/documentation/accessibility/performing-accessibility-audits-for-your-app)
  fails the test when something has no name or is too small to tap. Name the checks. The full audit also fails
  on Apple's own controls: on an ordinary form in iOS 26 it reported the standard Save button, text field and
  footer for contrast and text size.
- **Large text:** launch the app with very large text and keep a screenshot. Look for words cut off or
  overlapping.

```swift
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
```

Passing doesn't prove the screen works with VoiceOver. That needs a person to try it on a phone.

## Concurrency

Swift 6 rejects code that could touch the same data from two places at once. Two settings change what it
accepts, so match the project and don't change either in passing:

- [`SWIFT_DEFAULT_ACTOR_ISOLATION: MainActor`](https://developer.apple.com/documentation/xcode/build-settings-reference)
  makes all code run on the main thread unless it says otherwise. Without it, mark the classes that screens
  read `@MainActor` yourself.
- `SWIFT_VERSION: "6.0"` turns these problems from warnings into errors.

When the compiler complains, find out which value crosses between threads and make it a `struct` or an
`actor`. Don't silence it with `@unchecked Sendable` or `nonisolated(unsafe)`. Don't use `DispatchQueue.main`
in new code. A SwiftData object must stay with the context that made it: pass its `persistentModelID`
instead.

## Tests

| What changed | Test it with |
|---|---|
| A rule, a sum, a parser | Swift Testing: `@Test`, `#expect` |
| A model or a save | Swift Testing, with a store in memory |
| A request | Swift Testing, with a made-up response |
| A screen | One UI test that does the task, keeps a screenshot and runs the audit |
| "It remembers" | A UI test that saves, quits the app, opens it again and looks |

- Write UI tests in XCTest, as `ios-cloud-build` shows. Apple now [also allows Swift
  Testing](https://developer.apple.com/documentation/xcode/adding-tests-to-your-xcode-project) for them, but
  this plugin hasn't tried that.
- Mark a test that touches a `@MainActor` class `@MainActor`.
- Wait with `waitForExistence(timeout:)`. Never `sleep`.
- Give two buttons that can be on screen together different titles, such as "Save count" and "Save", or the
  test can't tell which to tap.
- Saved data outlives a UI test, so each test makes its own unique record or starts with an empty store in
  memory.

## The order of work

1. Model and rules first, with their unit tests.
2. The screen: content, then empty and failed.
3. A way in to it from an existing screen. A screen nobody can reach isn't done.
4. The UI test.
5. Check the new files fall under a target's `sources`, then hand over to `ios-cloud-build` for the quick
   checks, the Mac run and the screenshots. Read each screenshot for clipped text, missing titles and a
   keyboard over the button.
6. Tell the user what they can now do, what ran in the simulator, and what only a real phone can show. Explain
   an Apple term the first time it affects them, from
   `${CLAUDE_PLUGIN_ROOT}/references/plain-language-terms.md`; its first lines say how.

## Worked example

> "Let me write a note after counting."

- **Read:** lowest iOS 26, Swift 6, no default isolation. One screen, no navigation.
- **Decide:** notes are records, so SwiftData. Writing one is a short task, so a sheet. The list is a place to
  go, so a push from the counter, which needs a `NavigationStack` at the root.
- **States:** no notes yet shows `ContentUnavailableView`. Save is disabled while the text is blank. A failed
  save shows an alert and keeps the text.
- **After saving:** does the count start again? The request doesn't say, so pick the likelier answer, and tell
  the user.
- **Left out:** deleting notes. Offer it; don't build it unasked.
- **Tests:** a unit test that a blank note is refused. A UI test that writes a note, quits, reopens and finds it,
  with a screenshot and the audit.
- **Report:** "You can now write notes, and they are still there after the app is closed. Both tests passed
  in the simulator. I haven't tried it with VoiceOver."

## Watch out

1. **Code that reads well and doesn't exist.** A made-up modifier looks fine until the Mac build. If you
   can't name its page, look it up.
2. **Saved, but only on screen.** A list that updates proves nothing about the disk. Only a relaunch does.
3. **A model changed without a default value.** It works on a clean simulator and can fail for everyone
   who already has the app.
4. **New files in the wrong folder.** Outside `sources`, they are silently left out.

Apple's documentation governs the linked facts, read on 2027-01-01. If it disagrees with this skill, follow
it and tell the user.

## Out of scope

- Choosing the stack or the screens: `ios-app-planning`. Building and reading results: `ios-cloud-build`.
- App Store rules, signing and TestFlight.
- Backends, sign-in, push notifications, purchases and iCloud sync.
- UIKit apps, games, and Apple Watch, TV or Vision apps.
