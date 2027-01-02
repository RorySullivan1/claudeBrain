**Build:** Not built. This copy of the project has no GitHub remote, so there is no Mac to build it on. To get it built, connect the project to a GitHub repository, push the `starred-counts` branch and open a pull request.

**What you can do now** (written, not yet proven): in Saved counts, each row has a star. Tap it to turn it on or off. Starred counts move to the top, newest first, and the rest follow in the same order. The star is saved on the phone, and the counts your 40 volunteers already have start without one.

**Screenshots:** none, since they come from the Mac run.

**Files:**
- `App/Model/SavedCount.swift`: remembers the star, with a default value so that existing data still opens.
- `App/Model/StarOrder.swift`: the starred-first rule.
- `App/Screens/SavedCountsView.swift`: the star button, and an alert if a star can't be saved.
- `UnitTests/StarOrderTests.swift` and `UITests/SavedCountsUITests.swift`: the order, and a star that is still there after the app is closed and opened again.

**Checks here:** `check_swift.py` found no syntax errors, and 4 unit tests passed on Linux. It can't check the screens or the saved data, and it isn't a build.

**Not tested:** anything on a real iPhone, and VoiceOver, which reads the screen aloud.

**For you to decide:** deleting a count hides a failed save (`App/Screens/SavedCountsView.swift:66`, `try? context.save()`), so a count could come back with no message. I left it alone; it is a small fix.
